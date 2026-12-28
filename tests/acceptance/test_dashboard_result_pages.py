"""결과 상세 페이지와 카드의 링크(REQ-341~344)."""
import json
import re
from pathlib import Path

from dashboard_fixtures import cfg_with, ci_artifact, ci_run, fake_gh, make_site, rebuild_site, snap
from td import dashboard_config, publish, results
from test_dashboard_collect import collect_env, run_collect  # noqa: F401 - collect_env는 fixture다
from test_dashboard_gitlab import SHA, URL, gitlab, job, lab_cfg, pipeline, run, suite  # noqa: F401 - gitlab은 fixture다
from test_dashboard_results import JACOCO, JUNIT_FAILED, card, junit, page

TRACE = "java.lang.AssertionError: bad\n\tat a.B.c(B.java:7)"


def failing(message: str, body: str = "") -> bytes:
    from xml.sax.saxutils import escape, quoteattr
    return (f'<testsuite><testcase classname="a.B" name="broken" time="1,234.5"><failure message={quoteattr(message)}>'
            f'{escape(body)}</failure></testcase><testcase classname="a.C" name="fine" time="0.25"/></testsuite>').encode()


def links(html: str, kind: str) -> dict:
    """그 줄의 칸 → 주소(링크가 없으면 None)."""
    cells = re.search(rf'<tr data-kind="{kind}".*?</tr>', card(html), re.S).group(0).split("<td")[1:]
    hrefs = [found.group(1) if (found := re.search(r'href="([^"]+)"', cell)) else None for cell in cells]
    return dict(zip(("kind", "tests", "line", "branch", "source") if len(cells) == 6 else ("kind", "tests", "coverage", "source"), hrefs))


def opened(root: Path, name: str, href: str) -> str:
    """카드의 링크를 연 페이지. `#` 뒤의 자리가 페이지 안에 있어야 한다."""
    path, _, anchor = href.partition("#")
    html = (root / "site" / "projects" / name / path).read_text()
    assert f'id="{anchor}"' in html
    return html


# --- REQ-341: 링크가 여는 곳 -----------------------------------------------------------------------------

def test_req341_counts_and_coverage_open_the_report(tmp_path, collect_env):
    gh = fake_gh(tmp_path, {"o/a": {"run_items": [ci_run(50, "failure")], "artifacts": [
        ci_artifact(1, "junit-unit", 50, {"r.xml": failing("bad", TRACE)}), ci_artifact(2, "coverage-unit", 50, {"j.xml": JACOCO}),
        ci_artifact(3, "junit-api", 50, {"r.xml": junit("x", "y~")}), ci_artifact(4, "junit-e2e", 50, {"r.xml": junit("e")})]}})
    out = run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    assert "projects/a/results/unit/detail/50.json" in out["written"]
    html = page(tmp_path, "a")
    source = "https://github.com/o/a/actions/runs/50"
    assert links(html, "unit") == {"kind": None, "tests": "results/unit/50.html#failed", "line": "results/unit/50.html#coverage",
                                   "branch": "results/unit/50.html#coverage", "source": source}
    assert links(html, "api") == {"kind": None, "tests": "results/api/50.html#tests", "coverage": None, "source": source}
    assert links(html, "e2e")["tests"] == "results/e2e/50.html#tests"
    unit = opened(tmp_path, "a", "results/unit/50.html#failed")
    assert "테스트 2건 중 1건이 실패했습니다" in unit and unit.count("at a.B.c(B.java:7)") == 1
    assert "1234.50초" in unit and "0.25초" in unit and f'href="{source}"' in unit
    opened(tmp_path, "a", "results/unit/50.html#coverage")
    assert re.search(r"demo/Calculator\.java</td>.*?4/5.*?1/2.*?>10</td>", unit, re.S)
    api = opened(tmp_path, "a", "results/api/50.html#tests")
    assert "실패가 없습니다" in api and "건너뜀" in api and "이 실행에는 커버리지 파일이 없습니다." in api
    # 다시 그린 파일 목록에 있어야 게시된다
    written = [path.relative_to(tmp_path / "site").as_posix() for path in rebuild_site(tmp_path / "site")]
    assert {f"projects/a/results/{kind}/50.html" for kind in ("unit", "api", "e2e")} <= set(written)


def test_req341_gitlab_opens_the_same_page(tmp_path, gitlab):
    gitlab.add("g/a", pipeline(9, "failed", job(1, status="failed", files={"t.xml": JUNIT_FAILED, "jacoco.xml": JACOCO})))
    run(tmp_path, lab_cfg(a="g/a"))
    found = links(page(tmp_path, "a"), "unit")
    assert found["tests"] == "results/unit/9.html#failed" and found["line"] == "results/unit/9.html#coverage"
    assert "expected: &lt;minus&gt; but was: &lt;plus&gt;" in opened(tmp_path, "a", found["tests"])


def test_req341_gitlab_test_report_gives_the_list(tmp_path, gitlab):
    """내려받을 파일이 없으면 테스트 리포트의 목록을 쓴다. 목록이 건수와 다르면 목록도 링크도 만들지 않는다."""
    cases = [{"status": "success", "name": "ok", "classname": "a.B", "execution_time": 0.1, "system_output": None},
             {"status": "failed", "name": "no", "classname": "a.B", "execution_time": 0.2, "system_output": TRACE}]
    whole, short = suite("unit-test", success=1, failed=1), suite("unit-test", success=5, failed=1)
    for name, report in (("whole", {**whole, "test_cases": cases}), ("short", {**short, "test_cases": cases})):
        gitlab.add(f"g/{name}", pipeline(9, "failed", job(1, status="failed"), report=[report]))
    run(tmp_path, lab_cfg(whole="g/whole", short="g/short"))
    assert "a.B.c(B.java:7)" in opened(tmp_path, "whole", links(page(tmp_path, "whole"), "unit")["tests"])
    assert links(page(tmp_path, "short"), "unit")["tests"] is None and "5/6" in card(page(tmp_path, "short"))


# --- REQ-345: 커밋 ---------------------------------------------------------------------------------------

def test_req345_commit_opens_on_github(tmp_path, collect_env):
    gh = fake_gh(tmp_path, {"o/a": {"run_items": [ci_run(50)], "artifacts": [ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a")})]}})
    run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    address = f'href="https://github.com/o/a/commit/{50:040x}"'
    assert address in card(page(tmp_path, "a")) and address in opened(tmp_path, "a", "results/unit/50.html#tests")


def test_req345_commit_opens_on_gitlab(tmp_path, gitlab):
    gitlab.add("g/sub/a", pipeline(9, "success", job(1, files={"r.xml": junit("a")})))
    run(tmp_path, lab_cfg(a="g/sub/a"))
    address = f'href="{URL}/g/sub/a/-/commit/{SHA}"'
    assert address in card(page(tmp_path, "a")) and address in opened(tmp_path, "a", "results/unit/9.html#tests")


def test_req345_pipeline_project_commit(tmp_path):
    """파이프라인 과제의 머리말 커밋도 연결한다. 저장소가 없는 과제나 커밋 번호가 아닌 값은 글자만 보인다."""
    commit = "b6f939355e8790202ddfc71e3f3507252745ed37"
    host = dashboard_config.Host("github", "github", "https://github.com")
    assert host.commit_url("o/a", commit) == f"https://github.com/o/a/commit/{commit}"
    assert [host.commit_url(*pair) for pair in ((None, commit), ("o/a", None), ("o/a", "main"), ("o/a", '"><b>'))] == [None] * 4
    site = make_site(tmp_path, runs={"p": [{"runId": "20261120T131022Z-abc1234"}]}, snapshots={"p": [snap()]},
                     config={"schema": 1, "projects": [{"name": "p", "sut": "p", "repo": "o/p"}]})
    run_file = next(site.rglob("run.json"))
    run_file.write_text(json.dumps({**json.loads(run_file.read_text()), "commit": commit}))
    rebuild_site(site)
    html = (site / "projects" / "p" / "index.html").read_text()
    assert f'href="https://github.com/o/p/commit/{commit}" title="커밋 보기" rel="noopener noreferrer">커밋 {commit[:7]}</a> · ' in html


# --- REQ-342: 열 것이 없을 때 ----------------------------------------------------------------------------

def test_req342_no_report_no_link(tmp_path, collect_env):
    gh = fake_gh(tmp_path, {
        "o/broken": {"run_items": [ci_run(52, "failure"), ci_run(50, at="2026-11-20T01:00:00Z")],
                     "artifacts": [ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a")})]},
        "o/empty": {"run_items": [ci_run(52), ci_run(50, at="2026-11-20T01:00:00Z")],
                    "artifacts": [ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a")})]},
        "o/lost": {"run_items": [ci_run(50)], "artifacts": [ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a")})]}})
    run_collect(tmp_path, cfg_with(plain=["broken", "empty", "lost"]), gh=gh, env=collect_env)
    # 결과 없이 실패한 까닭은 실행 로그에만 있다
    assert links(page(tmp_path, "broken"), "unit")["tests"] == "https://github.com/o/broken/actions/runs/52"
    assert links(page(tmp_path, "empty"), "unit")["tests"] is None
    detail = tmp_path / "site" / "projects" / "lost" / "results" / "unit" / "detail" / "50.json"
    for text in ("{", json.dumps({**json.loads(detail.read_text()), "run": "49"})):
        detail.write_text(text)
        html = page(tmp_path, "lost")
        assert links(html, "unit")["tests"] is None and "1/1" in card(html)


# --- REQ-343: 공개해도 되는 글만 --------------------------------------------------------------------------

def test_req343_messages_are_masked_and_escaped(tmp_path, collect_env):
    secrets = ["eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.abcDEF123", "ghp_abcdefghijklmnop1234", "glpat-abcdefgh12345678",
               "hunter2secret", "dXNlcjpwYXNzd29yZA=="]
    body = (f"<script>alert(1)</script> Authorization: Bearer {secrets[0]} {secrets[1]} {secrets[2]}\n"
            f"jdbc://db?user=a&password={secrets[3]} Basic {secrets[4]}\nat /home/runner/work/a/B.java /Users/me/x.py /var/folders/ab/c")
    gh = fake_gh(tmp_path, {"o/a": {"run_items": [ci_run(50, "failure")], "artifacts": [
        ci_artifact(1, "junit-unit", 50, {"r.xml": failing("bad", body)})]}})
    run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    html = opened(tmp_path, "a", links(page(tmp_path, "a"), "unit")["tests"])
    files = [tmp_path / "site" / "projects" / "a" / "results" / "unit" / name for name in ("50.html", "detail/50.json")]
    for path in files:
        text = path.read_text()
        assert not [value for value in secrets if value in text]
        publish.check_no_home_in_file(path, path.name)       # 업로드 전 게이트를 지난다
    assert "&lt;script&gt;" in html and "<script>alert" not in html
    assert "~/work/a/B.java" in html and "password=&lt;가림&gt;" in html


def test_req343_large_results_are_cut_and_say_so(monkeypatch):
    monkeypatch.setattr(results, "MAX_DETAIL_TESTS", 3)
    monkeypatch.setattr(results, "MAX_MESSAGE_CHARS", 10)
    collected = results.build(
        project="a", host="github", repo="o/a", kind="unit", source={"type": "github", "run": "1", "url": "https://x"},
        commit="0" * 40, branch="main", finished_at="2026-12-28T00:00:00Z", run_failed=True,
        bundles=[([junit("a", "b", "c", "d~", "e!"), failing("x" * 50)], [JACOCO])])
    assert collected.document["tests"] == {"passed": 4, "failed": 2, "skipped": 1}
    assert [case["status"] for case in collected.detail["tests"]] == ["failed", "failed", "skipped"]
    assert collected.detail["testsLeftOut"] == 4 and collected.detail["tests"][1]["message"] == "x" * 10 + "…"
    assert results._ranges([9, 3, 4, 5, 20, 21]) == "3-5, 9, 20-21"


def test_req343_trx_message_and_time():
    trx = ('<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><Results>'
           '<UnitTestResult testId="1" testName="T" outcome="Failed" duration="00:01:02.5000000"><Output><ErrorInfo>'
           '<Message>bad</Message><StackTrace>at X</StackTrace></ErrorInfo></Output></UnitTestResult></Results>'
           '<TestDefinitions><UnitTest id="1"><TestMethod className="N.C"/></UnitTest></TestDefinitions></TestRun>').encode()
    assert results.read_tests([[trx]]) == [results.Case("N.C", "T", "failed", 62.5, "bad\nat X")]


# --- REQ-344: 카드 밖은 그대로 -----------------------------------------------------------------------------

def test_req344_detail_is_not_read_as_a_result(tmp_path, collect_env):
    """상세 파일은 결과 JSON으로 읽히지 않고, 없어도 판정과 projects.json이 같다."""
    gh = fake_gh(tmp_path, {"o/a": {"run_items": [ci_run(50)], "artifacts": [ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a!")})]}})
    run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    project_dir = tmp_path / "site" / "projects" / "a"
    documents, dropped = results.load_all(project_dir, "unit")
    assert len(documents) == 1 and dropped == [] and results.problems_in(documents[0]) == []
    rebuild_site(tmp_path / "site")
    before = (tmp_path / "site" / "projects.json").read_text()
    (project_dir / "results" / "unit" / "detail" / "50.json").unlink()
    rebuild_site(tmp_path / "site")
    assert (tmp_path / "site" / "projects.json").read_text() == before
