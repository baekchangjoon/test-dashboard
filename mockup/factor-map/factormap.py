"""팩터 역추출 지도: 데이터 검사, 계산, 조립.

AI가 쓴 입력(JSON) -> validate() -> derive() -> render()
템플릿은 고정이고, 개수·조합·빠진 값은 전부 derive()가 계산한다.
"""
import hashlib
import itertools
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE_PATH = HERE / "template" / "factor-map.html"
TEMPLATE_LOCK_PATH = HERE / "template" / "template.sha256"
SCHEMA_PATH = HERE / "schema" / "factor-map.schema.json"
DATA_SLOT = "__FACTOR_MAP_DATA__"
COUNT_IN_PROSE = re.compile(r"\d+\s*개")


class TemplateChanged(Exception):
    """템플릿이 승인된 것과 다르다."""


def problem(code, path, message, fix):
    return {"code": code, "path": path, "message": message, "fix": fix}


# ---------- 검사 ----------

def _json_path(parts):
    return "$" + "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in parts)


def _shorten(value, limit=60):
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + "…"


def _schema_problem(error):
    path = _json_path(error.absolute_path)
    kind, limit = error.validator, error.validator_value
    description = error.schema.get("description", "") if isinstance(error.schema, dict) else ""
    if kind == "required":
        names = [n for n in limit if n not in error.instance]
        return problem("필드 없음", path, f"필수 필드가 없다: {', '.join(names)}", "규격의 required 목록을 채운다.")
    if kind == "additionalProperties":
        extra = [n for n in error.instance if n not in error.schema.get("properties", {})]
        return problem("모르는 필드", path, f"규격에 없는 필드다: {', '.join(extra)}",
                       "지운다. 개수·비율·조합은 화면이 계산하므로 넣을 자리가 없다.")
    if kind in ("enum", "const"):
        allowed = limit if kind == "enum" else [limit]
        return problem("허용 안 된 값", path, f"{_shorten(error.instance)}는 쓸 수 없다.",
                       "다음 중 하나로 바꾼다: " + ", ".join(map(str, allowed)))
    if kind == "maxLength":
        return problem("너무 김", path, f"{len(error.instance)}자다. 최대 {limit}자.", "뜻은 두고 줄인다. 칸 크기는 바꿀 수 없다.")
    if kind == "pattern":
        return problem("형식 틀림", path, f"{_shorten(error.instance)}가 형식에 맞지 않는다.",
                       description or f"정규식 {limit}에 맞춘다(줄바꿈 금지 포함).")
    if kind == "type":
        return problem("타입 틀림", path, f"{_shorten(error.instance)}의 타입이 틀렸다.", f"{limit} 타입으로 쓴다.")
    return problem("규격 위반", path, error.message[:200], description or f"규격의 {kind}: {_shorten(limit)}")


def _schema_problems(data):
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise SystemExit("jsonschema가 없다. 'python3 -m pip install jsonschema' 뒤에 다시 돌린다.") from exc
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    found = []
    for error in Draft202012Validator(schema).iter_errors(data):
        # anyOf(run)는 null이 아닌 쪽의 구체적인 오류를 보여 준다.
        inner = [e for e in error.context if e.validator != "type" or e.absolute_path != error.absolute_path]
        found.extend(_schema_problem(e) for e in (inner or [error]))
    return found


def _duplicates(names):
    seen, repeated = set(), []
    for name in names:
        if name in seen and name not in repeated:
            repeated.append(name)
        seen.add(name)
    return repeated


def _unique(found, items, key, path):
    for name in _duplicates(item[key] for item in items):
        found.append(problem("중복", path, f"{key} '{name}'가 두 번 이상 나온다.", "서로 다른 이름을 쓴다."))


def _endpoint_problems(endpoint, path, has_run, rounds):
    found = []
    factors = {f["id"]: f for f in endpoint["factors"]}
    domains = {fid: {v["id"] for v in f["domain"]} for fid, f in factors.items()}
    _unique(found, endpoint["factors"], "id", path + ".factors")
    _unique(found, endpoint["tests"], "name", path + ".tests")
    used = {fid: set() for fid in factors}

    for t_index, test in enumerate(endpoint["tests"]):
        for fid, item in test["values"].items():
            where = f"{path}.tests[{t_index}].values.{fid}"
            if fid not in factors:
                found.append(problem("없는 팩터", where, f"팩터 '{fid}'가 factors에 없다.",
                                     "있는 id로 고치거나 factors에 추가한다: " + ", ".join(factors)))
            elif item["value"] not in domains[fid]:
                found.append(problem("없는 값", where + ".value", f"'{item['value']}'가 팩터 '{fid}'의 domain에 없다.",
                                     "있는 id로 고치거나 domain에 추가한다: " + ", ".join(sorted(domains[fid]))))
            else:
                used[fid].add(item["value"])

    for f_index, factor in enumerate(endpoint["factors"]):
        f_path = f"{path}.factors[{f_index}]"
        _unique(found, factor["domain"], "id", f_path + ".domain")
        for other, allowed in factor.get("requires", {}).items():
            where = f"{f_path}.requires.{other}"
            if other not in factors or other == factor["id"]:
                found.append(problem("없는 팩터", where, f"'{other}'는 가리킬 수 없는 팩터다.", "같은 엔드포인트의 다른 팩터 id를 쓴다."))
                continue
            for value_id in allowed:
                if value_id not in domains[other]:
                    found.append(problem("없는 값", where, f"'{value_id}'가 팩터 '{other}'의 domain에 없다.",
                                         "있는 id를 쓴다: " + ", ".join(sorted(domains[other]))))
        for v_index, value in enumerate(factor["domain"]):
            where = f"{f_path}.domain[{v_index}]"
            is_used, missing = value["id"] in used[factor["id"]], value.get("missing")
            if missing and is_used:
                found.append(problem("빠진 값 모순", where + ".missing", f"테스트가 쓴 값 '{value['id']}'에 missing이 있다.",
                                     "missing을 지운다."))
            elif missing and factor.get("unknownDomain"):
                found.append(problem("빠진 값 모순", where + ".missing", "unknownDomain 팩터에는 빠진 값을 둘 수 없다.",
                                     "missing을 지우거나 unknownDomain을 지운다."))
            elif not missing and not is_used and not factor.get("unknownDomain"):
                found.append(problem("빠진 값 설명 없음", where, f"어떤 테스트도 '{value['id']}'를 쓰지 않는데 missing이 없다.",
                                     "missing에 priority, why, expect를 쓴다. 테스트가 쓴 값이면 tests의 values를 고친다."))
            result = (missing or {}).get("result")
            if result and not has_run:
                found.append(problem("실행 결과 모순", where + ".missing.result", "run이 null인데 실행 결과가 있다.",
                                     "run을 채우거나 result를 지운다."))
            elif result and result["passed"] > rounds:
                found.append(problem("실행 결과 모순", where + ".missing.result.passed",
                                     f"passed {result['passed']}가 run.rounds {rounds}보다 크다.", "실제 통과 횟수로 고친다."))
    return found


def _cross_problems(data):
    """규격(JSON Schema)으로 표현할 수 없는 검사."""
    found = []
    run, notes = data["run"], data["notes"]
    _unique(found, data["endpoints"], "id", "$.endpoints")
    for index, endpoint in enumerate(data["endpoints"]):
        found += _endpoint_problems(endpoint, f"$.endpoints[{index}]", run is not None, run["rounds"] if run else 0)

    if data["sourceUrl"] and data["commit"] not in data["sourceUrl"]:
        found.append(problem("주소 불일치", "$.sourceUrl", "주소에 commit이 들어 있지 않다.",
                             "읽은 커밋의 고정 주소를 쓴다. 브랜치 이름 주소는 줄 번호가 바뀐다."))
    if run and "run" not in notes:
        found.append(problem("필드 없음", "$.notes.run", "run이 있는데 돌린 방법 설명이 없다.", "notes.run에 문장을 쓴다."))
    if not run and "run" in notes:
        found.append(problem("실행 결과 모순", "$.notes.run", "run이 null인데 돌린 방법 설명이 있다.", "notes.run을 지운다."))
    for name, sentences in notes.items():
        for index, sentence in enumerate(sentences):
            hit = COUNT_IN_PROSE.search(sentence)
            if hit:
                found.append(problem("문장 속 개수", f"$.notes.{name}[{index}]", f"'{hit.group()}'처럼 개수가 들어 있다.",
                                     "개수를 뺀다. 화면이 데이터에서 세므로 문장의 숫자는 어긋날 수 있다."))
    if run:
        _unique(found, run["mutants"], "id", "$.run.mutants")
        existing = {t["name"] for e in data["endpoints"] for t in e["tests"]}
        created = {name for e in data["endpoints"] for f in e["factors"] for v in f["domain"]
                   for name in v.get("missing", {}).get("result", {}).get("tests", [])}
        for index, mutant in enumerate(run["mutants"]):
            for field, known, place in (("caughtByExisting", existing, "endpoints[].tests[].name"),
                                        ("caughtByNew", created, "missing.result.tests")):
                for name in mutant[field]:
                    if name not in known:
                        found.append(problem("없는 테스트", f"$.run.mutants[{index}].{field}", f"테스트 '{name}'가 {place}에 없다.",
                                             "이름을 그대로 옮긴다."))
    return found


def validate(data):
    """문제 목록을 돌려준다. 비어 있으면 통과."""
    return _schema_problems(data) or _cross_problems(data)


# ---------- 계산 ----------

def _annotate(tests, factors):
    """요청이 끝난 단계와, 값이 결과에 닿는지를 정한다."""
    by_id = {f["id"]: f for f in factors}
    continues = {f["id"]: {v["id"]: v["cont"] for v in f["domain"]} for f in factors}
    for test in tests:
        stop = None
        for factor in sorted(factors, key=lambda f: f["stage"]):
            used = test["values"].get(factor["id"])
            if used and not continues[factor["id"]][used["v"]]:
                stop = {"factor": factor["id"], "stage": factor["stage"]}
                break
        test["stop"] = stop
        for fid, used in test["values"].items():
            relevant = stop is None or by_id[fid]["stage"] <= stop["stage"]
            for other, allowed in by_id[fid].get("requires", {}).items():
                other_used = test["values"].get(other)
                relevant = relevant and bool(other_used) and other_used["v"] in allowed
            used["relevant"] = relevant


def _mark_moved(tests, factors):
    """팩터마다 가장 많이 쓰인 값을 기본으로 보고, 기본에서 바꾼 팩터를 표시한다."""
    baseline = {}
    for factor in factors:
        counts = {}
        for test in tests:
            used = test["values"].get(factor["id"])
            if used and used["relevant"]:
                counts[used["v"]] = counts.get(used["v"], 0) + 1
        if counts:
            baseline[factor["id"]] = max(counts, key=counts.get)
    for test in tests:
        test["moved"] = [fid for fid, used in test["values"].items()
                         if fid in baseline and used["relevant"] and used["v"] != baseline[fid]]


def _excluded(fa, a, fb, b):
    """조합에서 빼는 이유. 0=셈, 1=요청을 끝내는 값, 3=이 값에서는 다른 팩터가 의미 없음."""
    for left, right, right_value in ((fa, fb, b), (fb, fa, a)):
        allowed = left.get("requires", {}).get(right["id"])
        if allowed and right_value["id"] not in allowed:
            return 3
    return 0 if a["cont"] and b["cont"] else 1


def _pairs(tests, factors):
    pairs = []
    for fa, fb in itertools.combinations([f for f in factors if not f.get("unknownDomain")], 2):
        hits = {}
        for index, test in enumerate(tests):
            ua, ub = test["values"].get(fa["id"]), test["values"].get(fb["id"])
            if ua and ub and ua["relevant"] and ub["relevant"]:
                hits.setdefault((ua["v"], ub["v"]), []).append(index)
        cells, feasible, covered = [], 0, 0
        for a, b in itertools.product(fa["domain"], fb["domain"]):
            reason, found = _excluded(fa, a, fb, b), hits.get((a["id"], b["id"]), [])
            feasible += reason == 0
            covered += reason == 0 and bool(found)
            cells.append([reason, found] if found else reason)
        pairs.append({"fa": fa["id"], "fb": fb["id"], "cells": cells, "feasible": feasible, "covered": covered})
    return pairs


def _same_tests(tests):
    groups = {}
    for index, test in enumerate(tests):
        key = tuple(sorted((fid, used["v"]) for fid, used in test["values"].items() if used["relevant"]))
        groups.setdefault((key, test["outcome"]), []).append(index)
    return [group for group in groups.values() if len(group) > 1]


def _derive_value(value, run):
    missing = value.get("missing") or {}
    result, verdict = missing.get("result"), None
    if result:
        verdict = {"cls": result["verdict"], "note": result["note"], "passed": result["passed"],
                   "rounds": run["rounds"], "tests": result["tests"], "code": result["code"]}
    elif missing and run:
        verdict = {"cls": "none"}
    return {"id": value["id"], "label": value["label"], "kind": value["kind"], "cont": value["continues"],
            "src": value["source"], "origin": value["origin"], "miss": missing.get("priority"),
            "why": missing.get("why", ""), "expect": missing.get("expect", ""), "verdict": verdict}


def _derive_endpoint(endpoint, run):
    factors = [{**{k: f[k] for k in ("id", "label", "group", "stage", "unknownDomain", "requires") if k in f},
                "domain": [_derive_value(v, run) for v in f["domain"]]} for f in endpoint["factors"]]
    tests = [{"name": t["name"], "line": t["line"], "doc": t.get("doc", ""), "outcome": t["outcome"],
              "values": {fid: {"v": u["value"], "line": u["line"], "conf": u["how"], "code": u["code"], "note": u.get("note", "")}
                         for fid, u in t["values"].items()}} for t in endpoint["tests"]]
    _annotate(tests, factors)
    _mark_moved(tests, factors)
    for factor in factors:
        for value in factor["domain"]:
            users = [i for i, t in enumerate(tests) if t["values"].get(factor["id"], {}).get("v") == value["id"]]
            value["tests"] = users
            value["relevantTests"] = [i for i in users if tests[i]["values"][factor["id"]]["relevant"]]
    return {"id": endpoint["id"], "title": endpoint["title"], "file": endpoint["file"], "factors": factors,
            "tests": tests, "pairs": _pairs(tests, factors), "same": _same_tests(tests)}


def _summary(endpoints):
    tests = [t for e in endpoints for t in e["tests"]]
    values = [v for e in endpoints for f in e["factors"] if not f.get("unknownDomain") for v in f["domain"]]
    missing = [v for v in values if v["miss"]]
    ran = [v for v in missing if v["verdict"] and v["verdict"]["cls"] != "none"]
    how = [u["conf"] for t in tests for u in t["values"].values()]
    return {"tests": len(tests), "factors": sum(len(e["factors"]) for e in endpoints),
            "oneFactorTests": sum(len(t["moved"]) <= 1 for t in tests),
            "values": len(values), "valuesUsed": sum(bool(v["tests"]) for v in values),
            "missing": len(missing), "missingHigh": sum(v["miss"] == "high" for v in missing),
            "ran": len(ran), "passed": sum(v["verdict"]["passed"] == v["verdict"]["rounds"] for v in ran),
            "pairFeasible": sum(p["feasible"] for e in endpoints for p in e["pairs"]),
            "pairCovered": sum(p["covered"] for e in endpoints for p in e["pairs"]),
            "conf": {name: how.count(name) for name in ("static", "derived", "name")}}


def derive(data):
    """검사를 통과한 입력에서 화면이 그릴 데이터를 만든다."""
    run = data["run"]
    endpoints = [_derive_endpoint(e, run) for e in data["endpoints"]]
    head = {k: data[k] for k in ("schemaVersion", "synthetic", "system", "generator", "repo", "commit", "commitDate",
                                 "generatedOn", "sourceUrl", "notes")}
    view_run = run and {"environment": run["environment"], "rounds": run["rounds"],
                        "mutants": [{"id": m["id"], "label": m["label"], "where": m["where"],
                                     "old": m["caughtByExisting"], "new": m["caughtByNew"]} for m in run["mutants"]]}
    return {**head, "run": view_run, "summary": _summary(endpoints), "endpoints": endpoints}


# ---------- 조립 ----------

def template_hash():
    return hashlib.sha256(TEMPLATE_PATH.read_bytes()).hexdigest()


def load_template():
    expected = TEMPLATE_LOCK_PATH.read_text(encoding="utf-8").strip()
    if template_hash() != expected:
        raise TemplateChanged("template/factor-map.html이 승인된 템플릿과 다르다. 결과를 만들 때는 템플릿을 고치지 않는다: "
                              "'git checkout -- template/factor-map.html'로 되돌린다. "
                              "사람이 일부러 바꾼 것이면 'python3 render.py --accept-template'으로 승인한다.")
    return TEMPLATE_PATH.read_text(encoding="utf-8")


def embed_json(value):
    """HTML과 <script> 안에 그대로 넣어도 안전한 JSON."""
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def render(data):
    template = load_template()
    assert template.count(DATA_SLOT) == 1, "템플릿의 데이터 자리는 하나여야 한다"
    return template.replace(DATA_SLOT, embed_json(derive(data)))


def template_parts():
    """다른 페이지(목업의 P01)에 같은 템플릿을 끼울 때 쓰는 조각."""
    template = load_template()

    def between(start, end):
        return template.split(start, 1)[1].split(end, 1)[0].strip()

    return {"css": between('<style data-part="css">', "</style>"),
            "markup": between("<!--part:markup-->", "<!--/part:markup-->"),
            "js": between('<script data-part="js">', "</script>")}
