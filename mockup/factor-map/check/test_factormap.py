"""검사·계산·조립 테스트.  python3 -m unittest discover -s check"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import factormap  # noqa: E402
import render  # noqa: E402


def used(value, how="static"):
    return {"value": value, "line": 1, "how": how, "code": "x"}


def tiny():
    """팩터 2개, 테스트 3개, 빠진 값 1개. 손으로 셀 수 있는 크기다."""
    def value(value_id, continues=True, **extra):
        return {"id": value_id, "label": value_id, "kind": "valid", "continues": continues, "source": "A.java:1", "origin": "분기 조건", **extra}
    return {
        "schemaVersion": "1.0", "synthetic": True, "system": "s", "generator": "g", "repo": "o/n", "commit": "abcdef1",
        "commitDate": "2026-01-01", "generatedOn": "2026-01-02", "sourceUrl": "https://example.com/abcdef1/",
        "notes": {"read": ["a"], "extraction": ["b"], "domain": ["c"], "limits": ["d"]},
        "endpoints": [{
            "id": "e", "title": "GET /e", "file": "ETest.java",
            "factors": [
                {"id": "auth", "label": "auth", "group": "인증", "stage": 0, "domain": [value("ok"), value("bad", False)]},
                {"id": "size", "label": "size", "group": "본문", "stage": 1, "domain": [
                    value("small"), value("big"), value("huge", missing={"priority": "high", "why": "w", "expect": "x"})]}],
            "tests": [
                {"name": "t1", "line": 1, "outcome": "200", "values": {"auth": used("ok"), "size": used("small")}},
                {"name": "t2", "line": 2, "outcome": "200", "values": {"auth": used("ok"), "size": used("big")}},
                {"name": "t3", "line": 3, "outcome": "401", "values": {"auth": used("bad"), "size": used("small")}}]}],
        "run": None}


def with_run(data):
    data["run"] = {"environment": "env", "rounds": 3, "mutants": [
        {"id": "M1", "label": "m", "where": "w", "caughtByExisting": ["t1"], "caughtByNew": ["new1"]}]}
    data["notes"]["run"] = ["r"]
    data["endpoints"][0]["factors"][1]["domain"][2]["missing"]["result"] = {
        "verdict": "catch", "note": "n", "passed": 3, "tests": ["new1"], "code": "c"}
    return data


class ValidateTest(unittest.TestCase):
    def codes(self, data):
        return [p["code"] for p in factormap.validate(data)]

    def assert_only(self, code, change, base=tiny):
        data = base()
        change(data)
        found = factormap.validate(data)
        self.assertEqual({p["code"] for p in found}, {code}, found)
        self.assertTrue(all(p["path"].startswith("$") and p["fix"] for p in found))

    def test_valid_inputs_pass(self):
        self.assertEqual(self.codes(tiny()), [])
        self.assertEqual(self.codes(with_run(tiny())), [])
        for sample in (ROOT / "samples").glob("*.json"):
            self.assertEqual(self.codes(json.loads(sample.read_text(encoding="utf-8"))), [], sample.name)

    def test_schema_errors(self):
        self.assert_only("필드 없음", lambda d: d.pop("system"))
        self.assert_only("모르는 필드", lambda d: d.update(missingCount=3))
        self.assert_only("허용 안 된 값", lambda d: d["endpoints"][0]["factors"][0]["domain"][0].update(kind="정상"))
        self.assert_only("너무 김", lambda d: d["endpoints"][0].update(title="가" * 41))
        self.assert_only("형식 틀림", lambda d: d["endpoints"][0]["factors"][0]["domain"][0].update(source="A.java"))
        self.assert_only("형식 틀림", lambda d: d["notes"].update(read=["두\n줄"]))
        self.assert_only("형식 틀림", lambda d: d.update(sourceUrl="javascript:alert(1)/"))
        self.assert_only("타입 틀림", lambda d: d.update(synthetic="yes"))

    def test_run_errors_point_inside_run(self):
        data = with_run(tiny())
        del data["run"]["rounds"]
        found = factormap.validate(data)
        self.assertEqual([(p["code"], p["path"]) for p in found], [("필드 없음", "$.run")])

    def test_reference_errors(self):
        tests = lambda d: d["endpoints"][0]["tests"]
        factors = lambda d: d["endpoints"][0]["factors"]
        self.assert_only("없는 팩터", lambda d: tests(d)[0]["values"].update(nope=used("ok")))
        self.assert_only("없는 값", lambda d: tests(d)[0]["values"].update(auth=used("nope")))
        self.assert_only("없는 팩터", lambda d: factors(d)[1].update(requires={"nope": ["ok"]}))
        self.assert_only("없는 값", lambda d: factors(d)[1].update(requires={"auth": ["nope"]}))
        self.assert_only("중복", lambda d: tests(d)[1].update(name="t1"))
        self.assert_only("없는 테스트", lambda d: d["run"]["mutants"][0].update(caughtByExisting=["nope"]), lambda: with_run(tiny()))
        self.assert_only("주소 불일치", lambda d: d.update(sourceUrl="https://example.com/main/"))

    def test_missing_must_agree_with_tests(self):
        domain = lambda d: d["endpoints"][0]["factors"][1]["domain"]
        self.assert_only("빠진 값 설명 없음", lambda d: domain(d)[2].pop("missing"))
        self.assert_only("빠진 값 모순", lambda d: domain(d)[0].update(missing={"priority": "low", "why": "w", "expect": "x"}))

    def test_run_must_agree_with_results(self):
        self.assert_only("실행 결과 모순", lambda d: (d.update(run=None), d["notes"].pop("run")), lambda: with_run(tiny()))
        self.assert_only("실행 결과 모순",
                         lambda d: d["endpoints"][0]["factors"][1]["domain"][2]["missing"]["result"].update(passed=4),
                         lambda: with_run(tiny()))

    def test_counts_in_prose_are_refused(self):
        self.assert_only("문장 속 개수", lambda d: d["notes"].update(read=["테스트 67개를 읽었다."]))


class DeriveTest(unittest.TestCase):
    def test_hand_counted(self):
        view = factormap.derive(tiny())
        summary, endpoint = view["summary"], view["endpoints"][0]
        self.assertEqual((summary["tests"], summary["values"], summary["valuesUsed"], summary["missing"]), (3, 5, 4, 1))
        self.assertEqual([t["moved"] for t in endpoint["tests"]], [[], ["size"], ["auth"]])
        self.assertEqual(endpoint["tests"][2]["stop"], {"factor": "auth", "stage": 0})
        self.assertFalse(endpoint["tests"][2]["values"]["size"]["relevant"])
        # auth=ok와 이어지는 size 3종만 센다. 그중 small, big을 썼다.
        self.assertEqual([(p["feasible"], p["covered"]) for p in endpoint["pairs"]], [(3, 2)])

    def test_input_is_not_changed(self):
        data = tiny()
        before = copy.deepcopy(data)
        factormap.derive(data)
        self.assertEqual(data, before)

    def test_value_without_result_is_marked_not_run(self):
        data = with_run(tiny())
        del data["endpoints"][0]["factors"][1]["domain"][2]["missing"]["result"]
        data["run"]["mutants"] = []
        self.assertEqual(factormap.validate(data), [])
        view = factormap.derive(data)
        self.assertEqual(view["endpoints"][0]["factors"][1]["domain"][2]["verdict"], {"cls": "none"})
        self.assertEqual(view["summary"]["ran"], 0)


class RenderTest(unittest.TestCase):
    def test_only_the_data_slot_changes(self):
        template = factormap.load_template()
        before, after = template.split(factormap.DATA_SLOT)
        page = factormap.render(tiny())
        self.assertTrue(page.startswith(before) and page.endswith(after))

    def test_data_cannot_break_out_of_the_script(self):
        data = tiny()
        data["system"] = "</script><b>x"
        page = factormap.render(data)
        self.assertNotIn("</script><b>x", page)

    def test_edited_template_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            edited, data_file = Path(folder) / "t.html", Path(folder) / "d.json"
            edited.write_text(factormap.TEMPLATE_PATH.read_text(encoding="utf-8") + " ", encoding="utf-8")
            data_file.write_text(json.dumps(tiny()), encoding="utf-8")
            with mock.patch.object(factormap, "TEMPLATE_PATH", edited):
                self.assertEqual(render.main([str(data_file), "-o", str(Path(folder) / "o.html")]), 2)
                self.assertEqual(render.main([str(data_file), "--check"]), 2)
                self.assertEqual(render.main([str(data_file), "--check", "--json"]), 2)
            self.assertFalse((Path(folder) / "o.html").exists())

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            data_file = Path(folder) / "d.json"
            data_file.write_text("{,", encoding="utf-8")
            self.assertEqual(render.main([str(data_file), "--check"]), 1)
            data_file.write_text(json.dumps(tiny()), encoding="utf-8")
            self.assertEqual(render.main([str(data_file), "--check"]), 0)


if __name__ == "__main__":
    unittest.main()
