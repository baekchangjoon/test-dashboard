"""팩터 조합 페이지(REQ-358~364): 데이터 검사, 계산, 조립, 스크립트의 흐름.

모델은 부르지 않는다. 스크립트 테스트는 정해진 답을 쓰는 가짜 claude를 TD_REAL_CLAUDE로 끼운다.
`fixtures/factor-page/order-api.json`은 목업(mockup/factor-views)에 쓴 order-api 자료를 새 규격으로 옮긴 것이다.
"""
import json
import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

from dashboard_fixtures import open_page, serve
from td import factor_page as fp
from td.repo_links import RepoLinks

REPO_ROOT = Path(__file__).resolve().parents[2]
ORDER_API = REPO_ROOT / "tests" / "fixtures" / "factor-page" / "order-api.json"
SCRIPT = REPO_ROOT / "pipeline" / "factor-page.sh"
COMMIT = "83ea6fdb51934a6202084aeb660d92de8e0e9b56"

JAVA_TEST = """package a;
class ItemIT {
  // @Test void commentedOut() {}
  @Test
  @DisplayName("creates")
  void creates() { post(1).then().statusCode(201); }

  @ParameterizedTest
  void rejectsZero() { post(0).then().statusCode(400); }
}
"""


def _order_api() -> dict:
    return json.loads(ORDER_API.read_text(encoding="utf-8"))


def _small() -> dict:
    """팩터 둘, 테스트 둘인 자료. ItemIT의 줄 번호와 맞는다."""
    test = "src/test/java/a/ItemIT.java"
    code = "src/main/java/a/Item.java"
    value = lambda name, going, line, **more: {"id": name, "label": name, "continues": going, "at": f"{code}:{line}", **more}  # noqa: E731
    used = lambda name, line: {"value": name, "at": f"{test}:{line}", "how": "정적"}  # noqa: E731
    return {
        "schema": 1, "probe": {"ran": False, "note": "읽기만 함"}, "skipped": [],
        "endpoints": [{
            "id": "create", "name": "생성", "title": "POST /items", "at": f"{code}:1",
            "factors": [
                {"id": "count", "label": "개수", "short": "개수", "values": [
                    value("one", True, 1), value("zero", False, 2, outcome="400"),
                    value("minus", True, 2, missing={"why": "쓰지 않음", "expect": "400", "verdict": "확인 못 함", "predicted": "201"})]},
                {"id": "stock", "label": "재고", "short": "재고", "values": [
                    value("enough", True, 3), value("none", False, 3, missing={"why": "쓰지 않음", "expect": "409"})]}],
            "tests": [
                {"name": "creates", "at": f"{test}:6", "outcome": "201", "values": {"count": used("one", 6), "stock": used("enough", 6)}},
                {"name": "rejectsZero", "at": f"{test}:9", "outcome": "400", "values": {"count": used("zero", 9), "stock": used("enough", 9)}}]}]}


def _write_source(root: Path) -> Path:
    for name, text in {"src/test/java/a/ItemIT.java": JAVA_TEST, "src/main/java/a/Item.java": "class Item {\n}\n// end\n"}.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    return root


SCOPE = ["src/test/java/a/ItemIT.java"]


# --- REQ-359 검사 ------------------------------------------------------------------------------------------------
def test_req359_good_data_passes(tmp_path):
    assert fp.check(_small(), _write_source(tmp_path), SCOPE) == []
    assert fp.check(_order_api()) == []


def _break(path, value):
    def change(data):
        target = data["endpoints"][0]
        for key in path[:-1]:
            target = target[key]
        if value is None:
            del target[path[-1]]
        else:
            target[path[-1]] = value
    return change


@pytest.mark.parametrize("change, said", [
    (_break(["factors", 0, "values", 1, "continues"], "no"), "is not of type 'boolean'"),
    (_break(["factors", 0, "values", 1, "outcome"], "저장"), None),  # continues=false가 남아 있어 문제없다
    (_break(["tests", 1, "values", "count", "value"], "ten"), "값 'ten'가 팩터 'count'의 values에 없다"),
    (_break(["factors", 1, "values", 1, "missing"], None), "어떤 테스트도 쓰지 않는데 missing"),
    (_break(["factors", 0, "values", 0, "missing"], {"why": "x", "expect": "y"}), "테스트가 쓴 값인데 missing이 있다"),
    (_break(["factors", 0, "values", 2, "missing", "verdict"], "결함 의심"), "요청을 보내 본 값에만 붙인다"),
    (_break(["factors", 0, "values", 2, "missing", "actual"], "201"), "probe.ran이 false인데 actual이 있다"),
    (_break(["factors", 1, "requires"], {"none": ["x"]}), "가리킬 수 없는 팩터다"),
    (_break(["tests", 1, "name"], "creates"), "테스트 이름 'creates'가 두 번 나온다"),
])
def test_req359_contradictions(change, said):
    data = _small()
    change(data)
    problems = fp.check(data)
    assert (problems == []) if said is None else any(said in p for p in problems), problems


def test_req359_failed_response_needs_a_stopping_value():
    data = _small()
    zero = data["endpoints"][0]["factors"][0]["values"][1]
    zero["continues"] = True
    del zero["outcome"]
    assert any("rejectsZero" in p and "요청을 끝낸 값" in p for p in fp.check(data))


def test_req360_evidence_lines_and_missing_tests(tmp_path):
    src = _write_source(tmp_path)
    data = _small()
    tests = data["endpoints"][0]["tests"]
    tests[0]["at"] = "src/test/java/a/ItemIT.java:2"
    data["endpoints"][0]["at"] = "src/main/java/a/Item.java:99"
    data["endpoints"][0]["factors"][0]["values"][0]["at"] = "src/main/java/a/Gone.java:1"
    data["endpoints"][0]["factors"][0]["values"][1]["at"] = "../outside.java:1"
    problems = "\n".join(fp.check(data, src, SCOPE))
    assert "메서드 이름 'creates'이 없다" in problems and "줄이 파일 밖이다" in problems
    assert "파일이 없다: src/main/java/a/Gone.java" in problems and "파일이 없다: ../outside.java" in problems

    data = _small()
    del data["endpoints"][0]["tests"][1]
    data["endpoints"][0]["factors"][0]["values"][1]["missing"] = {"why": "x", "expect": "400"}
    assert fp.check(data, src, SCOPE) == ["범위의 테스트를 빠뜨렸다: src/test/java/a/ItemIT.java의 rejectsZero. endpoints나 skipped에 넣는다."]
    data["skipped"] = [{"name": "rejectsZero", "at": "src/test/java/a/ItemIT.java:9", "why": "준비만 한다"}]
    assert fp.check(data, src, SCOPE) == []


def test_req360_test_methods_skip_comments():
    assert fp.test_methods(JAVA_TEST) == ["creates", "rejectsZero"]
    assert fp.test_methods("@Test\nfun `works`() {}\n@TestFactory\nCollection<DynamicTest> all() {}") == ["works", "all"]


# --- REQ-361 계산 ------------------------------------------------------------------------------------------------
def test_req361_order_api_numbers_match_the_mockup():
    """첨부 화면의 숫자: 주문 생성 45개 중 22개가 끝까지 간다. 조합 수는 목업의 계산(factormap.derive)과 같다."""
    create, detail = fp.derive(_order_api())
    totals = []
    for e in (create, detail):
        cells = [c for p in e["pairs"] for c in p["c"]]
        totals.append((len(e["tests"]), sum(t["stop"] is None for t in e["tests"]),
                       sum(c == 0 or isinstance(c, list) for c in cells), sum(isinstance(c, list) for c in cells)))
    assert totals == [(45, 22, 684, 264), (22, 14, 200, 107)]


def test_req361_walk_stops_and_baseline():
    view = fp.derive(_small())[0]
    creates, rejects = view["tests"]
    assert creates["v"] == {"count": "one", "stock": "enough"} and creates["stop"] is None and creates["m"] == []
    assert rejects["v"] == {"count": "zero"} and rejects["stop"] == "count" and rejects["m"] == ["count"]
    count, stock = view["factors"]
    assert count["base"] == "one" and stock["dom"][0]["t"] == [0]                       # 닿지 않은 테스트는 세지 않는다
    # 칸 순서: one·zero·minus × enough·none. 끝내는 값은 세지 않는다(1)
    assert view["pairs"] == [{"a": "count", "b": "stock", "c": [[0], 1, 1, 1, 0, 1]}]


def test_req361_requires_drops_meaningless_values():
    data = _small()
    data["endpoints"][0]["factors"][1]["requires"] = {"count": ["minus"]}
    view = fp.derive(data)[0]
    assert view["tests"][0]["v"] == {"count": "one"}
    assert view["pairs"][0]["c"] == [3, 3, 3, 3, 0, 1]


# --- REQ-362 조립 ------------------------------------------------------------------------------------------------
def _payload(html: str) -> dict:
    return json.loads(re.search(r'id="factor-data">(.*?)</script>', html, re.S).group(1))


def test_req362_page_is_one_safe_file_with_links():
    data = _small()
    data["endpoints"][0]["factors"][0]["values"][2]["label"] = "</script><img src=x>"
    links = RepoLinks("github", "https://github.com/a/b")
    html = fp.render(data, system="items", commit=COMMIT, links=links, back="../index.html")
    assert "<img src=x>" not in html and html.count("</script>") == 2
    assert not re.search(r'(?:src|href)="(?!\$|")', html.split("<script")[0])            # 바깥 파일을 부르지 않는다
    page = _payload(html)
    assert page["head"]["back"] == "../index.html" and page["head"]["commitUrl"].endswith(COMMIT)
    assert page["endpoints"][0]["tests"][0]["url"] == f"https://github.com/a/b/blob/{COMMIT}/src/test/java/a/ItemIT.java#L6"
    plain = _payload(fp.render(_small(), system="items", commit=COMMIT, links=None))
    assert plain["head"]["repo"] is None and plain["endpoints"][0]["tests"][0]["url"] is None
    assert html == fp.render(data, system="items", commit=COMMIT, links=links, back="../index.html")  # 같은 입력이면 같은 페이지


def test_req362_committed_results_still_render():
    """저장소에 남긴 결과가 지금 규격과 맞는다."""
    saved = sorted((REPO_ROOT / "factor-page" / "generated").glob("*/factors.json"))
    assert saved, "저장된 결과가 하나도 없다"
    for path in saved:
        data = json.loads(path.read_text(encoding="utf-8"))
        assert fp.check(data) == [], path
        assert fp.render(data, system=path.parent.name, commit=json.loads((path.parent / "meta.json").read_text())["commit"], links=None)


# --- REQ-358·363 스크립트 -----------------------------------------------------------------------------------------
def _git(cwd, *args) -> str:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd, env=env,
                          check=True, capture_output=True, text=True)
    return done.stdout.strip()


def _repo(root: Path) -> str:
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "x")
    return _git(root, "rev-parse", "HEAD")


class _Bench:
    """가짜 SUT, 가짜 스킬 저장소, 답을 차례로 내는 가짜 claude."""

    def __init__(self, tmp: Path, answers: list[dict | None]):
        self.tmp, self.calls = tmp, tmp / "calls"
        self.calls.mkdir()
        sut = _write_source(tmp / "sut")
        _repo(sut)
        self.sut_file = tmp / "suts" / "items" / "sut.yaml"
        self.sut_file.parent.mkdir(parents=True)
        self.sut_file.write_text(yaml.safe_dump({"name": "items", "repo": str(sut), "ref": "main"}))
        self.sut_file.with_name("expected-tests.yaml").write_text(yaml.safe_dump({"blackbox": {"classes": {"ItemIT": 2}}}))
        skills = tmp / "work" / "tools" / "quality-skills"
        (skills / "skills" / "extract-factors").mkdir(parents=True)
        (skills / "skills" / "extract-factors" / "SKILL.md").write_text("skill")
        pin = yaml.safe_load((REPO_ROOT / "tools.pin.yaml").read_text())
        pin["qualitySkills"]["commit"] = _repo(skills)
        (tmp / "pin.yaml").write_text(yaml.safe_dump(pin))
        for number, answer in enumerate(answers, 1):
            if answer is not None:
                (tmp / f"answer-{number}.json").write_text(json.dumps(answer, ensure_ascii=False))
        fake = tmp / "claude"
        fake.write_text(f"""#!/usr/bin/env bash
n=$(( $(ls "{self.calls}" | wc -l) / 2 + 1 ))
cat > "{self.calls}/$n.stdin"; printf '%s\\n' "$@" > "{self.calls}/$n.args"
[[ -f "{tmp}/answer-$n.json" ]] || {{ echo boom >&2; exit 7; }}
[[ -f .claude/skills/extract-factors/SKILL.md && -f src/{SCOPE[0]} && -f factor-page.schema.json ]] || exit 8
cp "{tmp}/answer-$n.json" out/factors.json; echo "# report" > out/factors.md
echo '{{"type":"result","subtype":"success","is_error":false,"result":"끝","modelUsage":{{"m":{{}}}},"usage":{{}}}}'
""")
        fake.chmod(0o755)
        self.saved, self.page = tmp / "saved" / "items", tmp / "page.html"

    def run(self, *args) -> subprocess.CompletedProcess:
        env = {**os.environ, "TD_WORK_DIR": str(self.tmp / "work"), "TD_TOOLS_PIN": str(self.tmp / "pin.yaml"),
               "TD_REAL_CLAUDE": str(self.tmp / "claude"), "TD_FACTOR_PAGE_DIR": str(self.tmp / "saved"), "TMPDIR": str(self.tmp)}
        return subprocess.run([str(SCRIPT), "items", "--sut-file", str(self.sut_file), "--out", str(self.page), *args],
                              env=env, capture_output=True, text=True, timeout=120)

    def count(self) -> int:
        return len(list(self.calls.glob("*.args")))

    def arguments(self, number: int) -> list[str]:
        return (self.calls / f"{number}.args").read_text().split("\n")


def test_req358_one_command_then_reuse(tmp_path):
    bench = _Bench(tmp_path, [_small(), _small()])
    done = bench.run()
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == str(bench.page) and _payload(bench.page.read_text())["head"]["system"] == "items"
    assert {p.name for p in bench.saved.iterdir()} == {"factors.json", "factors.md", "meta.json"}
    assert not list(tmp_path.glob("td-factor.*"))                                        # 임시 폴더를 남기지 않는다
    assert "extract-factors" in (bench.calls / "1.stdin").read_text() and not any("할 일" in a for a in bench.arguments(1))
    assert bench.run().returncode == 0 and bench.count() == 1                            # 다시 돌리면 모델을 부르지 않는다
    assert bench.run("--regenerate").returncode == 0 and bench.count() == 2


def test_req363_read_only_gives_no_shell(tmp_path):
    bench = _Bench(tmp_path, [_small()])
    assert bench.run("--read-only").returncode == 0
    args = bench.arguments(1)
    assert "Bash" not in args[args.index("--tools") + 1] and "Bash" not in args[args.index("--allowedTools") + 1]
    assert "서비스를 띄우지 않는다" in (bench.calls / "1.stdin").read_text()


def test_req363_wrong_data_is_repaired_or_refused(tmp_path):
    wrong = _small()
    del wrong["endpoints"][0]["tests"][1]
    (tmp_path / "a").mkdir(), (tmp_path / "b").mkdir()
    bench = _Bench(tmp_path / "a", [wrong, _small()])
    done = bench.run()
    assert done.returncode == 0 and bench.count() == 2, done.stderr
    assert "rejectsZero" in (bench.calls / "2.stdin").read_text()                         # 무엇이 틀렸는지 알려 준다
    bench = _Bench(tmp_path / "b", [wrong, wrong, wrong])
    done = bench.run()
    assert done.returncode == 3 and bench.count() == 3 and "rejectsZero" in done.stderr
    assert not bench.saved.exists() and not bench.page.exists()


def test_req363_failed_call_keeps_the_saved_result(tmp_path):
    bench = _Bench(tmp_path, [_small()])
    assert bench.run().returncode == 0
    before = (bench.saved / "factors.json").read_bytes()
    done = bench.run("--regenerate")
    assert done.returncode == 2 and "boom" in done.stderr and (bench.saved / "factors.json").read_bytes() == before


def test_req364_own_run_of_the_skill(tmp_path):
    """작업 폴더만 만들어 직접 돌린 뒤 그 결과로 페이지를 만든다."""
    bench = _Bench(tmp_path, [])
    folder = tmp_path / "mine"
    assert bench.run("--workspace", str(folder)).returncode == 0
    assert (folder / "scope.txt").read_text().split() == SCOPE and "{{" not in (folder / "prompt.md").read_text()
    (folder / "out" / "factors.json").write_text(json.dumps(_small(), ensure_ascii=False))
    done = bench.run("--data", str(folder / "out"))
    assert done.returncode == 0 and bench.count() == 0 and bench.page.exists(), done.stderr


# --- REQ-362 화면(브라우저) ----------------------------------------------------------------------------------------
@pytest.mark.parametrize("width", [390, 1280])
def test_req362_views_in_a_browser(tmp_path, browser, width):
    (tmp_path / "index.html").write_text(fp.render(_order_api(), system="order-api", commit=COMMIT, links=None), encoding="utf-8")
    with serve(tmp_path) as url:
        page = open_page(browser, url + "index.html", width=width)
        assert page.locator("nav a").all_inner_texts() == ["조합 보기", "직접 조합"]
        assert page.inner_text("h1") == "거의 모든 테스트가 왼쪽 본선을 타다가 한 번만 벗어납니다"
        assert "2 / 45" in page.inner_text("#cap")
        for name, title in (("관문", "요청을 끝내는 문"), ("꽃잎", "빈 꽃잎이 가장 많은 팩터는")):
            page.click(f".head .seg a:text-is('{name}')")
            assert title in page.inner_text("h1")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.click("nav a:text-is('직접 조합')")
        assert page.locator(".mix select").count() == len(_order_api()["endpoints"][0]["factors"])
        page.context.close()
