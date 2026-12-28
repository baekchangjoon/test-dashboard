"""글자 링크(REQ-346~357). 목록은 docs/superpowers/specs/2026-12-28-dashboard-links-inventory.md."""
import json
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote, urlsplit

import pytest

from dashboard_fixtures import (REPORTS_RUN_ID, cfg_with, ci_artifact, ci_run, fake_gh, make_site, open_page, proj, proj_dir,  # noqa: F401
                                rebuild_site, serve, snap)
from td import ontology_html, repo_links, source_paths, state
from td.site import links, pages
from test_dashboard_collect import collect_env, run_collect, snapshot  # noqa: F401 - collect_env는 fixture다
from test_dashboard_gitlab import SHA, URL, gitlab, job, lab_cfg, pipeline, run  # noqa: F401 - gitlab은 fixture다
from test_dashboard_results import JACOCO, junit, page

COMMIT = "b6f939355e8790202ddfc71e3f3507252745ed37"
OTHER = "c37b2e472ccffba8fefc980fd14c841d9434cba4"
GITHUB = repo_links.RepoLinks("github", "https://github.com/o/a")
GITLAB = repo_links.RepoLinks("gitlab", "https://gitlab.example.com/g/s/a")
SONAR = "https://sonar.example.com/dashboard?id=a"


class Page(HTMLParser):
    """페이지의 링크(주소, 글자, class, title)와 id."""

    def __init__(self, text: str):
        super().__init__()
        self.links, self.ids, self.nested, self._open = [], [], 0, None
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.ids += [attrs["id"]] if attrs.get("id") else []
        if tag == "a":
            self.nested += self._open is not None
            self._open = SimpleNamespace(href=attrs.get("href"), text="", css=attrs.get("class") or "", title=attrs.get("title") or "",
                                         rel=attrs.get("rel") or "")

    def handle_data(self, data):
        if self._open is not None:
            self._open.text += data

    def handle_endtag(self, tag):
        if tag == "a" and self._open is not None:
            self.links.append(self._open)
            self._open = None

    def href(self, text: str) -> str | None:
        """그 글자의 링크 주소. 링크가 아니면 None."""
        found = {link.href for link in self.links if link.text.strip() == text}
        assert len(found) <= 1, (text, found)
        return found.pop() if found else None


def read(path: Path) -> Page:
    return Page(path.read_text(encoding="utf-8"))


# --- REQ-346: 주소의 모양 ----------------------------------------------------------------------------------

def test_req346_repository_addresses():
    assert GITHUB.commit(COMMIT) == f"https://github.com/o/a/commit/{COMMIT}"
    assert GITLAB.commit(COMMIT) == f"https://gitlab.example.com/g/s/a/-/commit/{COMMIT}"
    assert GITHUB.file(COMMIT, "src/A b.java", 3, 7) == f"https://github.com/o/a/blob/{COMMIT}/src/A%20b.java#L3-L7"
    assert GITLAB.file(COMMIT, "src/A.java", 3, 7) == f"https://gitlab.example.com/g/s/a/-/blob/{COMMIT}/src/A.java#L3-7"
    assert GITHUB.file(COMMIT, "src/A.java", 3, 3).endswith("#L3")
    assert GITHUB.compare(OTHER, COMMIT) == f"https://github.com/o/a/compare/{OTHER}...{COMMIT}"
    assert GITHUB.runs("main") == "https://github.com/o/a/actions?query=branch%3Amain"
    assert GITLAB.runs("main") == "https://gitlab.example.com/g/s/a/-/pipelines?ref=main"
    for bad in (None, "", "main", '"><b>'):
        assert GITHUB.commit(bad) is None and GITHUB.file(bad, "A") is None and GITHUB.compare(bad, COMMIT) is None
    assert GITHUB.file(COMMIT, None) is None and GITHUB.file(COMMIT, "../x") is None


def test_req346_macro_escapes_and_marks():
    template = pages.jinja_env().from_string('{% from "_links.html.j2" import lk %}{{ lk(text, link) }}')

    def drawn(text, link):
        return template.render(text=text, link=link)
    assert drawn("<b>", None) == "&lt;b&gt;" and drawn("3", "") == "3"
    assert drawn("<b>", "#a") == '<a class="lk" href="#a">&lt;b&gt;</a>'
    assert drawn("1", 'x"y') == '<a class="lk" href="x&#34;y">1</a>'
    assert 'rel="noopener noreferrer"' in drawn("1", "https://x.example")
    locked = drawn("OK", links.sonar_measure(SONAR))
    assert 'class="lk lk-auth"' in locked and "로그인 필요" in locked


# --- REQ-347: 저장소 주소를 run에 남기기 ----------------------------------------------------------------------

@pytest.mark.parametrize("clone, found", [
    ("https://github.com/o/a.git", ("github", "https://github.com/o/a")),
    ("https://user:secret@github.com/o/a", ("github", "https://github.com/o/a")),
    ("git@github.com:o/a.git", ("github", "https://github.com/o/a")),
    ("ssh://git@gitlab.example.com:2222/g/s/a.git", ("gitlab", "https://gitlab.example.com/g/s/a")),
    ("https://bitbucket.org/o/a", None), ("/srv/git/a.git", None), ("../a", None), ("", None), ("http://github.com/o/a", None),
])
def test_req347_clone_address(clone, found):
    result = repo_links.from_clone_url(clone)
    assert (result and (result.type, result.url)) == found


def test_req347_only_public_repository_is_recorded(tmp_path, monkeypatch, capsys):
    sut = tmp_path / "sut.yaml"
    sut.write_text("name: a\nrepo: https://github.com/o/a.git\nsources: src/main/java\n")
    assert repo_links.describe(sut, public=lambda _links: True) == \
        {"type": "github", "url": "https://github.com/o/a", "sources": "src/main/java"}
    assert repo_links.describe(sut, public=lambda _links: False) is None
    seen = {}

    def fake_run(args, **options):
        seen.update(args=args, env=options["env"])
        return SimpleNamespace(returncode=128)
    monkeypatch.setenv("GIT_ASKPASS", "/usr/bin/print-password")
    monkeypatch.setattr(subprocess, "run", fake_run)
    assert repo_links.main([str(sut)]) == 0 and capsys.readouterr().out.strip() == "null"
    # 저장된 자격 증명으로 읽히면 비공개인데 공개로 잘못 안다
    assert "credential.helper=" in seen["args"] and seen["env"]["GIT_ASKPASS"] == "true"
    assert seen["env"]["HOME"] != str(Path.home()) and seen["env"]["GIT_TERMINAL_PROMPT"] == "0"
    assert repo_links.main([str(tmp_path / "none.yaml")]) == 0 and repo_links.main([]) == 0


def test_req347_state_init_keeps_repository(tmp_path):
    base = ["--run-id", "r", "--sut", "a", "--commit", COMMIT]
    repository = {"type": "github", "url": "https://github.com/o/a", "sources": "src"}
    for name, extra in (("with", ["--repository-json", json.dumps(repository)]), ("none", ["--repository-json", "null"]), ("old", [])):
        (tmp_path / name).mkdir()
        assert state.main(["init", str(tmp_path / name), *base, *extra]) == 0
        saved = json.loads((tmp_path / name / "run.json").read_text())
        assert saved.get("repository") == (repository if name == "with" else None) and ("repository" in saved) == (name == "with")
    assert repo_links.from_dict(None) is None
    assert repo_links.from_dict({"type": "github", "url": "javascript:alert(1)"}) is None


# --- REQ-348: 첫 화면 --------------------------------------------------------------------------------------

def test_req348_home(tmp_path):
    ci = {"runs": 10, "successes": 8, "failures": 2, "successRate": 0.8, "lastFailed": True, "history": [1] * 8 + [0, 0],
          "failedChecks": 1, "failedCheckNames": ["lint"], "checksUrl": "https://github.com/o/a/actions/runs/9/job/1",
          "recent": [{"run": str(n), "url": f"https://github.com/o/a/actions/runs/{n}", "at": "", "ok": n < 8} for n in range(10)]}
    site = make_site(tmp_path, snapshots={"a": [snap(ci=ci, sonar={"gate": "ERROR", "vulnerabilities": 3})], "quiet": [snap(ci_runs=0, sonar=None)]},
                     config={"schema": 1, "projects": [{"name": "a", "repo": "o/a"}, {"name": "quiet", "repo": "o/quiet"}]})
    before = rebuild_site(site) and (site / "projects.json").read_text()
    html = (site / "index.html").read_text()
    home = Page(html.split('data-name="a"')[1].split("</tr>")[0])
    assert home.href("a") == "projects/a/index.html"
    assert home.href("80.0%") == "projects/a/index.html#ci-history"
    assert home.href("실패") == "projects/a/index.html#quality-sonar-gate"
    assert home.href("Sonar 품질 게이트 실패") == "projects/a/index.html#quality-sonar-gate"
    assert home.href("Sonar 취약점 3건") == "projects/a/index.html#quality-sonar-vulnerabilities"
    assert home.href("기본 브랜치의 최근 CI 실패") == "https://github.com/o/a/actions/runs/9"
    assert home.href("최신 커밋의 검사 실패: lint") == "https://github.com/o/a/actions/runs/9/job/1"
    assert 'data-filter-link="crit"' in html and 'data-filter-link="none"' in html and html.count("data-sort-link=") == 3
    # 값이 없는 칸은 링크가 아니다
    row = Page(html.split('data-name="quiet"')[1].split("</tr>")[0])
    assert {link.text for link in row.links} <= {"quiet", "2026-11-20"}
    assert "href" not in json.loads(before)["projects"][0]["status"] and "recent" not in before


# --- REQ-349, 350: 과제 페이지와 CI 이력 ------------------------------------------------------------------------

def test_req350_history_cells_open_their_run(tmp_path, collect_env):
    items = [ci_run(53, "failure"), ci_run(52, "cancelled"), ci_run(51), ci_run(50, "failure")]
    checks = [{"name": "build", "conclusion": "failure"}, {"name": "ok", "conclusion": "success"}]
    gh = fake_gh(tmp_path, {"o/a": {"run_items": items, "checks": checks},
                            "o/b": {"run_items": items, "checks": [*checks, {"name": "e2e", "conclusion": "failure"}]}})
    run_collect(tmp_path, cfg_with(plain=["a", "b"]), gh=gh, env=collect_env)
    ci = snapshot(tmp_path, "a")["ci"]
    assert ci["history"] == [0, 1, 0] and [(item["run"], item["ok"]) for item in ci["recent"]] == [("50", False), ("51", True), ("53", False)]
    assert ci["checksUrl"] == "https://github.com/o/a/actions/runs/9/job/2000"      # 하나면 그 검사
    assert snapshot(tmp_path, "b")["ci"]["checksUrl"] == f"https://github.com/o/b/commit/{77:040x}/checks"      # 여럿이면 목록
    html = page(tmp_path, "a")
    cells = re.search(r'<div class="hist".*?</div>', html, re.S).group(0)
    assert re.findall(r'href="([^"]+)"', cells) == [f"https://github.com/o/a/actions/runs/{n}" for n in (50, 51, 53)]
    assert "성공 · 2026-11-21 01:00 UTC" in cells
    # 주소가 이력과 맞지 않거나 없으면(예전 스냅숏) 칸만 그린다
    latest = tmp_path / "site" / "projects" / "a"
    for path in [latest / "latest.json", *latest.glob("snapshots/*.json")]:
        data = json.loads(path.read_text())
        data["ci"]["recent"] = data["ci"]["recent"][:2]
        path.write_text(json.dumps(data))
    old = re.search(r'<div class="hist".*?</div>', page(tmp_path, "a"), re.S).group(0)
    assert "href" not in old and old.count("<i") == 3


def test_req349_sonar_values_open_sonar_and_say_login(tmp_path):
    sonar = {"gate": "OK", "coverage": 80.0, "bugs": 0, "vulnerabilities": 2, "url": SONAR}
    site = make_site(tmp_path, snapshots={"a": [snap(sonar=sonar)], "old": [snap(sonar={**sonar, "url": None})]},
                     config={"schema": 1, "projects": [{"name": "a", "repo": "o/a"}, {"name": "old", "repo": "o/old"}]})
    for path in (site / "projects" / "old").rglob("*.json"):
        data = json.loads(path.read_text())
        data["sonar"].pop("url")
        path.write_text(json.dumps(data))
    rebuild_site(site)
    current = read(site / "projects" / "a" / "index.html")
    assert current.href("80.0%") == "https://sonar.example.com/component_measures?id=a&metric=coverage"
    assert current.href("통과") == SONAR
    marked = [link for link in current.links if (link.href or "").startswith("https://sonar.example.com")]
    assert marked and all("lk-auth" in link.css and "로그인" in link.title for link in marked)
    assert "로그인해야 볼 수 있습니다" in (site / "projects" / "a" / "index.html").read_text()
    old = (site / "projects" / "old" / "index.html").read_text()
    assert "sonar.example.com" not in old and "로그인해야" not in old and "80.0%" in old


def test_req349_pipeline_values_open_their_report(proj_dir):
    site = proj_dir
    pet = read(site / "projects" / "pet" / "index.html")
    base = f"../../suts/pet/runs/{REPORTS_RUN_ID}/"
    hrefs = {link.href for link in pet.links}
    for target in ("coverage/coverage.html?suite=blackbox#tc-table", "tia/tia.html", "sonar/sonar.html#quality-gate",
                   "sonar/sonar.html?type=BUG#issues", "coverage/coverage.html?suite=e2e-base-r1#tc-table",
                   "compare/compare.html#arm-base", "compare/compare.html#metric-passed", "index.html#stages-title"):
        assert f"{base}{target}" in hrefs, target
    assert {"#panel-runs"} <= hrefs


# --- REQ-351: 결과 상세의 테스트와 파일 ------------------------------------------------------------------------

@pytest.mark.parametrize("name, path", [
    ("com.x.ATest", "core/src/test/java/com/x/ATest.java"), ("com.x.ATest$Inner", "core/src/test/java/com/x/ATest.java"),
    ("tests.test_foo.TestFoo", "tests/test_foo.py"), ("tests.test_foo", "tests/test_foo.py"), ("src/a.test.ts", "src/a.test.ts"),
    ("com.x.Twin", None), ("로그인하면 된다", None), ("com.x.Missing", None), ("", None), ("..", None),
])
def test_req351_test_class_to_file(name, path):
    tree = source_paths.Tree(["core/src/test/java/com/x/ATest.java", "a/com/x/Twin.java", "b/com/x/Twin.java", "tests/test_foo.py",
                              "src/a.test.ts", "README.md"])
    assert tree.test_class(name) == path


def test_req351_coverage_name_to_file():
    tree = source_paths.Tree(["core/src/main/java/com/x/A.java", "web/src/main/java/com/x/A.java", "core/src/main/java/com/x/B.java"])
    assert tree.source("com/x/B.java") == tree.source("module-core/com/x/B.java") == "core/src/main/java/com/x/B.java"
    assert tree.source("com/x/A.java") is None and tree.source("core/com/x/A.java") == "core/src/main/java/com/x/A.java"
    assert tree.source("") is None and tree.source("C.java") is None


def _calculator(tree: list[str], **extra) -> dict:
    artifacts = [ci_artifact(1, "junit-unit", 50, {"r.xml": junit("fine", "broken!").replace(b'classname="C"', b'classname="demo.CalcTest"')}),
                 ci_artifact(2, "coverage-unit", 50, {"j.xml": JACOCO})]
    return {"run_items": [ci_run(50, "failure")], "artifacts": artifacts, "tree": tree, **extra}


def test_req351_github_result_page_opens_files_and_lines(tmp_path, collect_env):
    tree = ["src/main/java/demo/Calculator.java", "src/test/java/demo/CalcTest.java"]
    gh = fake_gh(tmp_path, {"o/a": _calculator(tree), "o/cut": _calculator(tree, truncated=True), "o/none": {
        key: value for key, value in _calculator(tree).items() if key != "tree"}})
    out = run_collect(tmp_path, cfg_with(plain=["a", "cut", "none"]), gh=gh, env=collect_env)
    assert not [reason for reason in out["reasons"] if "결과" in reason]
    page(tmp_path, "a")
    result = read(tmp_path / "site" / "projects" / "a" / "results" / "unit" / "50.html")
    blob = f"https://github.com/o/a/blob/{50:040x}/"
    assert result.href("demo/Calculator.java") == f"{blob}src/main/java/demo/Calculator.java"
    assert result.href("10") == f"{blob}src/main/java/demo/Calculator.java#L10"
    assert result.href("demo.CalcTest") == f"{blob}src/test/java/demo/CalcTest.java"
    assert result.href("main 브랜치") == "https://github.com/o/a/tree/main" and result.href("1/2") == "#tests"
    for name in ("cut", "none"):        # 목록이 잘렸거나 못 읽으면 글자만 남는다
        text = (tmp_path / "site" / "projects" / name / "results" / "unit" / "50.html").read_text()
        assert "demo/Calculator.java" in text and "/blob/" not in text


def test_req351_gitlab_reads_every_page_of_the_tree(tmp_path, gitlab):
    gitlab.add("g/a", pipeline(9, "failed", job(1, status="failed", files={"t.xml": junit("x"), "jacoco.xml": JACOCO})))
    gitlab.projects["g/a"]["tree"] = [f"docs/{n:03}.md" for n in range(150)] + ["src/main/java/demo/Calculator.java"]
    run(tmp_path, lab_cfg(a="g/a"))
    page(tmp_path, "a")
    result = read(tmp_path / "site" / "projects" / "a" / "results" / "unit" / "9.html")
    assert result.href("demo/Calculator.java") == f"{URL}/g/a/-/blob/{SHA}/src/main/java/demo/Calculator.java"
    assert result.href("10") == f"{URL}/g/a/-/blob/{SHA}/src/main/java/demo/Calculator.java#L10"
    assert len(gitlab.paths("/repository/tree")) == 2


# --- REQ-352, 353: 실행 페이지와 리포트 --------------------------------------------------------------------------

def test_req352_run_page(tmp_path):
    from dashboard_fixtures import make_local_run_with_reports, render_site
    run_dir = make_local_run_with_reports(tmp_path / "local")
    meta = json.loads((run_dir / "run.json").read_text())
    for repository in ({"type": "github", "url": "https://github.com/o/pet", "sources": "src/main/java"}, None):
        meta.update(commit=COMMIT, repository=repository)
        (run_dir / "run.json").write_text(json.dumps(meta))
        site = render_site(tmp_path / ("with" if repository else "old"), run_dir, config=cfg_with(pipeline="pet"))
        folder = site / "suts" / "pet" / "runs" / REPORTS_RUN_ID
        run_page = read(folder / "index.html")
        commit = f"https://github.com/o/pet/commit/{COMMIT}" if repository else None
        assert run_page.href(COMMIT) == commit and run_page.href("pet") == "../../index.html"
        assert run_page.href("S11 SonarQube") == "sonar/sonar.html" and run_page.href("S08 커버리지 집계") == "coverage/coverage.html"
        assert run_page.href("S00 준비") == "stages/S00.json" and run_page.href("S13 게시") is None
        compare = (folder / "compare" / "compare.html").read_text()
        assert ("https://github.com/o/pet/commit/" in compare) == bool(repository)
        broken = [item for item in _broken_links(site) if item[0].startswith("suts/")]
        assert not broken, broken


def test_req353_sonar_report():
    doc = {"projectKey": "a", "dashboardUrl": SONAR, "ceTaskId": None, "qualityGate": {"status": "ERROR", "conditions": [
        {"status": "ERROR", "metricKey": "new_bugs"}]}, "measures": {"code_smells": "3", "coverage": None},
        "issues": {"fetched": 1, "total": 1, "truncated": False, "items": [
            {"key": "K", "rule": "java:S1192", "severity": "MAJOR", "type": "BUG", "component": "a:src/A.java", "line": 7, "message": "m",
             "link": "https://sonar.example.com/project/issues?id=a&open=K"}]},
        "hotspots": {"fetched": 0, "total": 0, "truncated": False, "items": []}}
    html = pages.jinja_env().get_template("sonar.html.j2").render(
        doc=doc, css_href="app.css", static_href="", nav_html=None, rows=200, max_items=10, links=links,
        run_links=links.RunLinks(run_id="r", commit=COMMIT, repo=GITHUB))
    found = Page(html)
    assert found.href("java:S1192") == "https://rules.sonarsource.com/java/RSPEC-1192/"
    assert found.href("a:src/A.java:7") == f"https://github.com/o/a/blob/{COMMIT}/src/A.java#L7"
    assert found.href("3") == "https://sonar.example.com/component_measures?id=a&metric=code_smells" and found.href("ERROR") == SONAR
    assert '<tr data-type="BUG" data-severity="MAJOR">' in html
    assert links.sonar_rule("custom:Rule") is None and links.sonar_rule(None) is None


def test_req353_class_names_and_lines(tmp_path):
    context = links.RunLinks(commit=COMMIT, repo=GITHUB, sources="src/main/java", source_files=("p/A.java", "q/A.java", "p/BService.java"))
    assert context.class_file("BService#run") == f"https://github.com/o/a/blob/{COMMIT}/src/main/java/p/BService.java"
    assert context.class_file("p.A$Inner") == f"https://github.com/o/a/blob/{COMMIT}/src/main/java/p/A.java"
    assert context.class_file("A") is None and context.class_file("Service") is None and links.NO_LINKS.class_file("A") is None
    source = tmp_path / "A.java.html"
    source.write_text('<span class="nc" id="L12">x</span><span class="fc" id="L30">y</span>')
    # 선언 줄(10)에는 자리가 없다. 그 메서드 안의 첫 줄로 가고, 다른 메서드의 줄로는 가지 않는다
    assert links.jacoco_line(source, 10, 20) == 12 and links.jacoco_line(source, 13, 20) is None
    assert links.jacoco_line(tmp_path / "none", 1, 2) is None


# --- REQ-354: 온톨로지 --------------------------------------------------------------------------------------

def test_req354_ontology_classes_open_files(tmp_path):
    (tmp_path / "src" / "main" / "p").mkdir(parents=True)
    (tmp_path / "src" / "main" / "p" / "Ctl.java").write_text("class Ctl {}")
    (tmp_path / "run.json").write_text(json.dumps({"commit": COMMIT, "repository": {
        "type": "github", "url": "https://github.com/o/a", "sources": "main"}}))
    context = ontology_html.run_links(tmp_path, tmp_path / "src")
    doc = {"nodes": [{"props": {"handler": "p.Ctl#list"}}, {"props": {"javaType": "java.lang.String"}}, {}]}
    assert ontology_html.class_files(doc, context) == {"p.Ctl#list": f"https://github.com/o/a/blob/{COMMIT}/main/p/Ctl.java"}
    assert ontology_html.class_files(doc, ontology_html.run_links(None, None)) == {}


# --- REQ-355: 깨진 링크 -------------------------------------------------------------------------------------

def _broken_links(site: Path) -> list[tuple[str, str]]:
    """사이트 안 링크 가운데 파일이나 자리(#)가 없는 것. 외부 도구가 만든 HTML 안쪽은 보지 않는다."""
    broken, todo, parsed = [], [site / "index.html"], {}
    tool = re.compile(r"/(cucumber|hotspot|tia|ontology|html)/")
    while todo:
        path = todo.pop()
        if path in parsed:
            continue
        parsed[path] = read(path)
        assert parsed[path].nested == 0, path
        relative = path.relative_to(site).as_posix()
        if tool.search(f"/{relative}"):
            continue
        for link in parsed[path].links:
            parts = urlsplit(link.href or "")
            if parts.scheme or not link.href or relative.startswith("suts/") and "_test/" in link.href:
                continue
            target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
            if not target.is_file() and target.name not in ("hosting.html",) and "_test" not in target.parts:
                broken.append((relative, link.href))
            elif target.suffix == ".html" and target.is_file():
                fragment = unquote(parts.fragment)
                if fragment and not re.match(r"(ep|case|slot):", fragment) and not tool.search(target.as_posix()) \
                        and fragment not in read(target).ids and "run 페이지</title>" not in target.read_text():
                    broken.append((relative, link.href))
                todo.append(target)
    return broken


def test_req355_no_broken_links(proj_dir):
    assert _broken_links(proj_dir) == []


# --- 브라우저: 누르는 동작 -------------------------------------------------------------------------------------

def test_req348_355_clicks_in_a_browser(proj, browser):
    page = open_page(browser, proj + "index.html")
    page.click('a[data-sort-link="ci.successRate"]')
    assert page.locator('th[data-col="ci.successRate"]').get_attribute("aria-sort") == "ascending"
    page.goto(proj + "projects/pet/index.html#quality-sonar-bugs")
    assert page.locator("[role=tabpanel]:visible").get_attribute("id") == "panel-quality"
    page.goto(proj + f"suts/pet/runs/{REPORTS_RUN_ID}/coverage/coverage.html?suite=blackbox#tc-table")
    assert page.locator("#suite-filter").input_value() == "blackbox"
    page.context.close()
