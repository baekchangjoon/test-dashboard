"""공통 결과 형식과 수집 방식 설정(REQ-323~334). 가짜 gh만 쓰고 실제 서버에는 닿지 않는다."""
import json
import re
from pathlib import Path

import pytest
import yaml

from dashboard_fixtures import cfg_with, ci_artifact, ci_run, fake_gh, load_cfg, make_site, rebuild_site, status_of
from td import dashboard_config, results
from td.dashboard_config import ConfigError
from td.site import metrics
from test_dashboard_collect import collect_env, run_collect, snapshot  # noqa: F401 - collect_env는 fixture다

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLES = REPO_ROOT / "tests" / "fixtures" / "results"
JUNIT_FAILED = (SAMPLES / "junit-failed.xml").read_bytes()
JACOCO = (SAMPLES / "jacoco.xml").read_bytes()


def junit(*cases: str) -> bytes:
    """`이름`, `이름!`(실패), `이름~`(건너뜀)으로 JUnit XML을 만든다."""
    marks = {"!": "<failure/>", "~": "<skipped/>"}
    body = "".join(f'<testcase classname="C" name="{case.rstrip("!~")}">{marks.get(case[-1], "")}</testcase>'
                   for case in cases)
    return f'<testsuite name="s">{body}</testsuite>'.encode()


def result(root: Path, name: str, kind: str, run: int) -> dict:
    return json.loads((root / "site" / "projects" / name / "results" / kind / f"{run}.json").read_text())


def result_files(root: Path, name: str) -> list[str]:
    folder = root / "site" / "projects" / name / "results"
    return sorted(str(path.relative_to(folder)) for path in folder.rglob("*.json"))


def page(root: Path, name: str) -> str:
    rebuild_site(root / "site")
    return (root / "site" / "projects" / name / "index.html").read_text()


def card(html: str) -> str:
    found = re.search(r'<div class="card" id="ci-results">.*?\n</div>\n', html, re.S)
    return found.group(0) if found else ""


def row(html: str, kind: str) -> str:
    text = re.search(rf'<tr data-kind="{kind}".*?</tr>', card(html), re.S).group(0)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()


# --- REQ-323, 324: 변환기 -----------------------------------------------------------------------------

def test_req323_counts_from_real_files():
    assert results.count_tests([[JUNIT_FAILED]]) == {"passed": 2, "failed": 1, "skipped": 0}
    # 파일 끝의 전체 counter(LINE 4/5, BRANCH 1/2)와 같다
    assert results.count_coverage([JACOCO]) == {"line": {"covered": 4, "total": 5}, "branch": {"covered": 1, "total": 2}}


def test_req323_same_test_in_several_bundles_counts_once():
    count = results.count_tests
    assert count([[junit("a", "b!")], [junit("a!", "b", "c~")]]) == {"passed": 0, "failed": 2, "skipped": 1}
    assert count([[junit("a~")], [junit("a")]]) == {"passed": 1, "failed": 0, "skipped": 0}
    # 한 묶음 안에서 이름이 같은 테스트(매개변수 테스트, 여러 모듈)는 따로 센다
    assert count([[junit("a", "a"), junit("a!")]]) == {"passed": 2, "failed": 1, "skipped": 0}
    assert count([[junit()]]) is None and count([]) is None
    assert count([[b"<project/>"]]) is None


def test_req323_coverage_merges_by_line():
    once = results.count_coverage([JACOCO])
    assert results.count_coverage([JACOCO, JACOCO]) == once       # 두 JDK에서 만든 같은 보고서
    other = JACOCO.replace(b'<report name="collect-trial">', b'<report name="other-module">')
    assert results.count_coverage([JACOCO, other])["line"] == {"covered": 8, "total": 10}
    cobertura = (b'<coverage><packages><package><classes><class filename="a.py"><methods/><lines>'
                 b'<line number="1" hits="1"/><line number="2" hits="0" branch="true" condition-coverage="50% (1/2)"/>'
                 b'</lines></class></classes></package></packages></coverage>')
    assert results.count_coverage([cobertura]) == {"line": {"covered": 1, "total": 2}, "branch": {"covered": 1, "total": 2}}
    no_branch = cobertura.replace(b' branch="true" condition-coverage="50% (1/2)"', b"")
    assert results.count_coverage([no_branch])["branch"] is None


def test_req323_trx():
    trx = ('<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><Results>'
           '<UnitTestResult testId="1" testName="A" outcome="Passed"/><UnitTestResult testId="2" testName="B" outcome="Failed"/>'
           '<UnitTestResult testId="3" testName="C" outcome="NotExecuted"/></Results></TestRun>').encode()
    assert results.count_tests([[trx]]) == {"passed": 1, "failed": 1, "skipped": 1}


def test_req324_untrusted_files_are_refused(monkeypatch):
    bomb = b'<!DOCTYPE t [<!ENTITY a "x"><!ENTITY b "&a;&a;">]><testsuite><testcase name="&b;"/></testsuite>'
    external = b'<!DOCTYPE t [<!ENTITY a SYSTEM "file:///etc/passwd">]><testsuite><testcase name="t">&a;</testcase></testsuite>'
    for body in (bomb, external, bomb.decode().encode("utf-16")):
        with pytest.raises(results.ResultError, match="엔티티"):
            results.count_tests([[body]])
    with pytest.raises(results.ResultError, match="XML"):
        results.count_tests([[b"<testsuite>"]])
    rules = results.standard_rules("unit")
    with pytest.raises(results.ResultError, match="묶음"):
        results.read_bundle(b"not a zip", rules, "junit-unit")
    import base64
    bundle = base64.b64decode(ci_artifact(1, "junit-unit", 1, {"a.xml": junit("a") + b" " * 5000})["zip"])
    monkeypatch.setattr(results, "MAX_FILE_BYTES", 1000)
    with pytest.raises(results.ResultError, match="너무 크다"):
        results.read_bundle(bundle, rules, "junit-unit")


# --- REQ-325, 326: 설정 ------------------------------------------------------------------------------

def load(tmp_path: Path, data: dict) -> dashboard_config.Config:
    path = tmp_path / "dashboard.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True))
    return dashboard_config.load(path, tmp_path / "suts")


def test_req325_schema_1_reads_as_before(tmp_path):
    """수집 설정을 뺀 schema 1 파일로 읽어도 과제 20개의 서버·방식이 기본값이고 나머지 설정이 같다."""
    current = yaml.safe_load((REPO_ROOT / "dashboard.yaml").read_text())
    old = {**current, "schema": 1,
           "projects": [{key: value for key, value in item.items() if key != "collect"} for item in current["projects"]]}
    path = tmp_path / "old.yaml"
    path.write_text(yaml.safe_dump(old, allow_unicode=True))
    before = dashboard_config.load(path, REPO_ROOT / "suts")
    after = dashboard_config.load(REPO_ROOT / "dashboard.yaml", REPO_ROOT / "suts")
    assert len(before.projects) == 20
    assert all(project.host == "github" and project.collect == dashboard_config.Collect() for project in before.projects)
    assert [(p.name, p.repo, p.sonar_key, p.sut) for p in before.projects] == \
           [(p.name, p.repo, p.sonar_key, p.sut) for p in after.projects]
    assert (before.status, before.home, before.project) == (after.status, after.home, after.project)


def test_req325_defaults_and_overrides(tmp_path):
    cfg = load(tmp_path, {"schema": 2, "defaults": {"collect": {"staleAfterDays": 30}}, "projects": [
        {"name": "a", "repo": "o/a"},
        {"name": "b", "repo": "o/b", "collect": {"staleAfterDays": 3, "files": {
            "unit": {"artifact": "x-*", "junit": ["a/*.xml", "b.xml"], "jacoco": "j.xml", "exclude": "no.xml"}}}}]})
    first, second = cfg.projects
    assert first.collect.stale_after_days == 30 and first.collect.rules("api") == results.standard_rules("api")
    assert second.collect.stale_after_days == 3 and second.collect.rules("e2e") == results.standard_rules("e2e")
    assert second.collect.rules("unit") == (
        results.FileRule(("x-*",), ("a/*.xml", "b.xml"), ("j.xml",), ("no.xml",)),)


GITLAB = {"lab": {"type": "gitlab", "url": "https://gitlab.example.com", "tokenEnv": "TD_GITLAB_TOKEN"}}


@pytest.mark.parametrize("data, words", [
    ({"schema": 1, "hosts": GITLAB, "projects": []}, ("hosts", "schema 2")),
    ({"schema": 1, "projects": [{"name": "a", "repo": "o/a", "collect": {}}]}, ("projects[0].collect", "schema 2")),
    ({"schema": 2, "projects": [{"name": "a", "repo": "o/a", "host": "nope"}]}, ("projects[0].host", "nope")),
    ({"schema": 2, "defaults": {"host": "nope"}, "projects": []}, ("defaults.host", "nope")),
    ({"schema": 2, "hosts": GITLAB, "projects": [{"name": "a", "repo": "g/s/a", "host": "lab"}]},
     ("projects[0].host", "아직 지원하지 않는다")),
    ({"schema": 2, "projects": [{"name": "a", "repo": "o/a", "collect": {"order": ["ci", "direct"]}}]},
     ("projects[0].collect.order", "direct", "아직 지원하지 않는다")),
    ({"schema": 2, "hosts": {"lab": {**GITLAB["lab"], "tokenEnv": "glpat-secret"}}, "projects": []}, ("tokenEnv",)),
    ({"schema": 2, "hosts": {"ghe": {"type": "github", "url": "https://ghe.example.com"}}, "projects": []},
     ("hosts.ghe.url",)),
    ({"schema": 2, "projects": [{"name": "a", "collect": {}}]}, ("projects[0].collect", "repo")),
    ({"schema": 2, "projects": [{"name": "a", "repo": "o/a", "collect": {"files": {"unit": {"artifact": "x"}}}}]},
     ("projects[0].collect.files.unit",)),
])
def test_req326_wrong_collection_settings_are_config_errors(tmp_path, data, words):
    with pytest.raises(ConfigError) as error:
        load(tmp_path, data)
    assert all(word in str(error.value) for word in words), str(error.value)


def test_req326_unused_gitlab_host_is_allowed(tmp_path):
    cfg = load(tmp_path, {"schema": 2, "hosts": GITLAB, "projects": [{"name": "a", "repo": "o/a"}]})
    assert cfg.hosts["lab"].token_env == "TD_GITLAB_TOKEN" and cfg.projects[0].host == "github"


# --- REQ-327 ~ 331: GitHub에서 고르기 ------------------------------------------------------------------

def test_req327_reads_standard_artifacts(tmp_path, collect_env):
    gh = fake_gh(tmp_path, {"o/a": {"run_items": [ci_run(50, "failure")], "artifacts": [
        ci_artifact(1, "junit-unit-jdk17", 50, {"m/TEST-a.xml": junit("a", "b"), "note.txt": "x"}),
        ci_artifact(2, "junit-unit-jdk21", 50, {"m/TEST-a.xml": junit("a", "b!")}),
        ci_artifact(3, "coverage-unit", 50, {"m/jacoco.xml": JACOCO}),
        ci_artifact(4, "junit-api", 50, {"r.xml": junit("x~", "y")}),
        ci_artifact(5, "other", 50, {"r.xml": junit("no")})]}})
    out = run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    unit, api = result(tmp_path, "a", "unit", 50), result(tmp_path, "a", "api", 50)
    assert unit["tests"] == {"passed": 1, "failed": 1, "skipped": 0} and unit["outcome"] == "measured"
    assert unit["coverage"]["line"] == {"covered": 4, "total": 5}
    assert unit["source"] == {"type": "github", "run": "50", "url": "https://github.com/o/a/actions/runs/50",
                              "workflow": "7", "artifacts": [1, 2, 3]}
    assert unit["commit"] == f"{50:040x}" and unit["branch"] == "main" and unit["finishedAt"] == "2026-11-21T01:00:00Z"
    assert api["tests"] == {"passed": 1, "failed": 0, "skipped": 1} and api["coverage"] is None
    assert results.problems_in(unit) == [] == results.problems_in(api)
    assert snapshot(tmp_path, "a")["sources"]["results"] == "ok" and out["status"] == "ok"
    assert {"projects/a/results/unit/50.json", "projects/a/results/api/50.json"} <= set(out["written"])
    assert not [call for call in gh.calls if "/artifacts/5/" in call[2]]


@pytest.mark.parametrize("conclusion, outcome, text", [
    ("failure", "failedWithoutResult", "결과 없이 실패"), ("success", "noResult", "결과 파일 없음")])
def test_req328_never_falls_back_to_last_success(tmp_path, collect_env, conclusion, outcome, text):
    """가장 최근 실행에 결과가 없으면 지난 성공을 보여 주지 않는다. 취소된 실행은 건너뛴다."""
    gh = fake_gh(tmp_path, {"o/a": {
        "run_items": [ci_run(53, "cancelled", at="2026-11-21T04:00:00Z"), ci_run(52, conclusion, at="2026-11-21T03:00:00Z"),
                      ci_run(51, at="2026-11-21T02:00:00Z", workflow=8), ci_run(50)],
        "artifacts": [ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a")})]}})
    run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    assert result_files(tmp_path, "a") == ["unit/52.json"]
    document = result(tmp_path, "a", "unit", 52)
    assert document["outcome"] == outcome and document["tests"] is None and document["coverage"] is None
    shown = row(page(tmp_path, "a"), "unit")
    assert text in shown and "1/1" not in shown


def test_req328_zero_tests_is_not_a_pass(tmp_path, collect_env):
    gh = fake_gh(tmp_path, {"o/a": {"run_items": [ci_run(50)], "artifacts": [
        ci_artifact(1, "junit-unit", 50, {"r.xml": junit()}), ci_artifact(2, "coverage-unit", 50, {"j.xml": JACOCO})]}})
    run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    assert result(tmp_path, "a", "unit", 50)["outcome"] == "noResult"


def test_req329_forks_branches_and_old_runs(tmp_path, collect_env):
    gh = fake_gh(tmp_path, {
        "o/fork": {"run_items": [ci_run(61, fork=True, at="2026-11-21T05:00:00Z"), ci_run(60)], "artifacts": [
            ci_artifact(1, "junit-unit", 61, {"r.xml": junit("evil")}, fork=True),
            ci_artifact(2, "junit-unit", 62, {"r.xml": junit("pr")}, branch="feature"),
            ci_artifact(3, "junit-unit", 60, {"r.xml": junit("a", "b")})]},
        # 최근 실행 30개에 없는 실행은 번호로 읽는다
        "o/old": {"run_items": [ci_run(71, workflow=9)], "old_runs": [ci_run(70, at="2026-11-01T00:00:00Z")],
                  "artifacts": [ci_artifact(4, "junit-unit", 70, {"r.xml": junit("a")})]},
        "o/none": {"run_items": [ci_run(80)]}})
    run_collect(tmp_path, cfg_with(plain=["fork", "old", "none"]), gh=gh, env=collect_env)
    assert result_files(tmp_path, "fork") == ["unit/60.json"] and result_files(tmp_path, "old") == ["unit/70.json"]
    assert result(tmp_path, "fork", "unit", 60)["tests"]["passed"] == 2
    assert result_files(tmp_path, "none") == [] and snapshot(tmp_path, "none")["sources"]["results"] == "none"
    assert "CI에 올라온 테스트 결과 파일이 없습니다." in card(page(tmp_path, "none"))
    assert "오래됨" in row(page(tmp_path, "old"), "unit") and "오래됨" not in row(page(tmp_path, "fork"), "unit")


def test_req329_old_runs_are_not_read_one_by_one(tmp_path, collect_env):
    old = [ci_run(number, at="2026-10-01T00:00:00Z") for number in range(1, 40)]
    artifacts = [ci_artifact(100 - run["id"], "junit-unit", run["id"], {"r.xml": junit("a")}) for run in old]
    gh = fake_gh(tmp_path, {"o/a": {"run_items": [ci_run(90, workflow=9)], "old_runs": old, "artifacts": artifacts}})
    run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    assert len([call for call in gh.calls if re.search(r"/actions/runs/\d+$", call[2])]) == 1


def test_req330_same_run_is_not_downloaded_again(tmp_path, collect_env):
    first = ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a!")})
    gh = fake_gh(tmp_path, {"o/a": {"run_items": [ci_run(50)], "artifacts": [first]}})
    downloads = lambda: [call[2] for call in gh.calls if call[2].endswith("/zip")]     # noqa: E731
    run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    out = run_collect(tmp_path, None, gh=gh, env=collect_env)
    assert len(downloads()) == 1 and not [path for path in out["written"] if "/results/" in path]
    assert snapshot(tmp_path, "a")["sources"]["results"] == "ok"
    # 보관 기간이 지나도 읽어 둔 값은 남는다
    gh.set("o/a", artifacts=[{**first, "expired": True}])
    run_collect(tmp_path, None, gh=gh, env=collect_env)
    assert result(tmp_path, "a", "unit", 50)["tests"]["failed"] == 1 and len(downloads()) == 1
    # 같은 실행을 다시 돌려 새 묶음이 생기면 새것으로 바꾼다
    gh.set("o/a", artifacts=[first, ci_artifact(9, "junit-unit", 50, {"r.xml": junit("a")})])
    run_collect(tmp_path, None, gh=gh, env=collect_env)
    assert result(tmp_path, "a", "unit", 50)["tests"] == {"passed": 1, "failed": 0, "skipped": 0}
    assert downloads()[-1].endswith("/artifacts/9/zip")


def test_req331_file_rules_split_one_bundle(tmp_path, collect_env):
    """저장소 설정의 spring-chaos-harness 규칙으로 한 묶음의 Unit과 E2E를 나눈다."""
    current = yaml.safe_load((REPO_ROOT / "dashboard.yaml").read_text())
    collect = next(item["collect"] for item in current["projects"] if item["name"] == "spring-chaos-harness")
    cfg = {"schema": 2, "projects": [{"name": "chaos", "repo": "o/chaos", "collect": collect}]}
    gh = fake_gh(tmp_path, {"o/chaos": {"run_items": [ci_run(50)], "artifacts": [ci_artifact(1, "gate-results", 50, {
        "build/TEST-io.x.ConfigTest.xml": junit("u1", "u2"), "build/TEST-io.x.DbFaultIT.xml": junit("e1"),
        "build/TEST-io.x.SqlFaultsSelfTest.xml": junit("e2!"), "build/report.html": "x"})]}})
    run_collect(tmp_path, cfg, gh=gh, env=collect_env)
    assert result(tmp_path, "chaos", "unit", 50)["tests"] == {"passed": 2, "failed": 0, "skipped": 0}
    assert result(tmp_path, "chaos", "e2e", 50)["tests"] == {"passed": 1, "failed": 1, "skipped": 0}
    assert result_files(tmp_path, "chaos") == ["e2e/50.json", "unit/50.json"]


# --- REQ-332, 333: 실패와 화면 --------------------------------------------------------------------------

def test_req332_failure_keeps_last_value_and_says_so(tmp_path, collect_env):
    good = ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a", "b!")})
    gh = fake_gh(tmp_path, {"o/a": {"run_items": [ci_run(50)], "artifacts": [good]}})
    run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    later = ci_run(51, at="2026-11-21T09:00:00Z")
    gh.set("o/a", run_items=[later, ci_run(50)], artifacts=[
        good, ci_artifact(2, "junit-unit", 51, {"r.xml": b"<broken"}), ci_artifact(3, "junit-api", 51, {"r.xml": junit("x")})])
    out = run_collect(tmp_path, None, gh=gh, env=collect_env)
    assert out["status"] == "degraded" and result_files(tmp_path, "a") == ["api/51.json", "unit/50.json"]
    snap = snapshot(tmp_path, "a")
    assert snap["sources"]["results"] == "failed" and snap["ci"]["runs"] == 2       # CI 값은 그대로 읽힌다
    assert [problem["source"] for problem in snap["problems"]] == ["results"]
    assert list(metrics._validator().iter_errors(snap)) == []
    html = page(tmp_path, "a")
    assert "수집 실패" in card(html) and "1/2" in row(html, "unit") and "2026-11-21 01:00" in row(html, "unit")
    assert "Unit test 결과를 읽지 못했다" in card(html)


@pytest.mark.parametrize("on", ["artifacts", "zip"])
def test_req332_server_errors_are_reported(tmp_path, collect_env, on):
    gh = fake_gh(tmp_path, {"o/a": {"run_items": [ci_run(50)], "fail": {"status": 500, "times": 9, "on": on},
                                    "artifacts": [ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a")})]}})
    run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    snap = snapshot(tmp_path, "a")
    assert snap["sources"]["results"] == "failed" and "HTTP 500" in snap["problems"][0]["reason"]
    assert result_files(tmp_path, "a") == [] and "수집 실패" in card(page(tmp_path, "a"))


def test_req333_source_label_and_values(tmp_path, collect_env):
    gh = fake_gh(tmp_path, {"o/a": {"run_items": [ci_run(50, "failure")], "artifacts": [
        ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a", "b", "c!", "d~")}),
        ci_artifact(2, "coverage-unit", 50, {"j.xml": JACOCO}),
        ci_artifact(3, "junit-e2e", 50, {"r.xml": junit("e")})]}})
    run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    html = page(tmp_path, "a")
    assert row(html, "unit") == ("Unit test 2/3 실패 1 · 건너뜀 1 80.0% 50.0% CI · GitHub 0000000 2026-11-21 01:00")
    assert row(html, "e2e") == "E2E test 1/1 결과 파일 없음 CI · GitHub 0000000 2026-11-21 01:00"
    assert 'href="https://github.com/o/a/actions/runs/50"' in card(html)


def test_req333_result_of_another_repo_is_not_shown(tmp_path, collect_env):
    gh = fake_gh(tmp_path, {repo: {"run_items": [ci_run(50)], "artifacts": artifacts} for repo, artifacts in (
        ("o/a", [ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a")})]), ("o/new", []))})
    run_collect(tmp_path, cfg_with(plain="a"), gh=gh, env=collect_env)
    run_collect(tmp_path, {"schema": 1, "projects": [{"name": "a", "repo": "o/new"}]}, gh=gh, env=collect_env)
    assert "결과 파일이 없습니다" in card(page(tmp_path, "a"))


# --- REQ-334: 상태 판정은 그대로 -------------------------------------------------------------------------

def test_req334_results_do_not_change_status(tmp_path, collect_env):
    """결과 파일이 실패를 담고 있어도 상태, 결론 문장, projects.json의 값이 결과가 없을 때와 같다."""
    collect_env.sonar.set_project("a", gate="OK", coverage="80.0", bugs="0", vulnerabilities="0", code_smells="0")
    documents = {}
    for label, artifacts in (("without", []), ("with", [ci_artifact(1, "junit-unit", 50, {"r.xml": junit("a!", "b!")})])):
        root = tmp_path / label
        gh = fake_gh(root, {"o/a": {"run_items": [ci_run(50)], "artifacts": artifacts}})
        run_collect(root, cfg_with(plain="a"), gh=gh, env=collect_env)
        rebuild_site(root / "site")
        documents[label] = json.loads((root / "site" / "projects.json").read_text())
    assert documents["with"] == documents["without"]
    assert status_of(tmp_path / "with" / "site", "a") == "good"
    assert "0/2" in row((tmp_path / "with" / "site" / "projects" / "a" / "index.html").read_text(), "unit")


def test_req334_old_snapshots_draw_the_same_page(tmp_path):
    """결과 수집이 없던 때의 스냅숏만 있는 과제에는 카드가 생기지 않는다."""
    from dashboard_fixtures import snap
    site = make_site(tmp_path, snapshots={"a": [snap(ci_runs=5)]}, config=cfg_with(plain="a"))
    rebuild_site(site, load_cfg(site))
    assert card((site / "projects" / "a" / "index.html").read_text()) == ""
