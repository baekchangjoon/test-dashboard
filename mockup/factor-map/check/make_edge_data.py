"""모양 검사용 극단 데이터를 만든다: 가장 작은 것과, 모든 글이 최대 길이인 것."""
import json
import sys
from pathlib import Path


def long_text(limit):
    return ("띄어쓰기없는긴글" * limit)[:limit]


def used(value, how, text):
    return {"value": value, "line": 1, "how": how, "code": text(140), "note": text(260)}


def build(text, endpoints, factors, with_run):
    def value(index, missing):
        item = {"id": f"v{index}", "label": text(40), "kind": ["valid", "boundary", "invalid"][index % 3], "continues": index != 1,
                "source": "a/B.java:1-2", "origin": text(40)}
        if missing:
            item["missing"] = {"priority": ["high", "med", "low"][index % 3], "why": text(260), "expect": text(260)}
            if with_run and index < 7:
                item["missing"]["result"] = {"verdict": ["catch", "rule", "blind", "same"][index % 4], "note": text(260), "passed": 1,
                                             "tests": [f"new{index}"], "code": text(600)}
        return item
    values = 3 if factors > 1 else 1
    extra = 5 if factors > 1 else 0
    return {
        "schemaVersion": "1.0", "synthetic": True, "system": text(60), "generator": text(60), "repo": text(60), "commit": "abcdef1",
        "commitDate": "2026-01-01", "generatedOn": "2026-01-01", "sourceUrl": "https://example.com/abcdef1/" if with_run else None,
        "notes": {name: [text(260)] * (5 if with_run else 1) for name in ["read", "extraction", "domain", "limits"] + (["run"] if with_run else [])},
        "endpoints": [{
            "id": f"e{e}", "title": text(40), "file": f"a/T{e}.java",
            "factors": [{"id": f"f{f}", "label": text(40), "group": text(40), "stage": f,
                         **({"unknownDomain": True} if factors > 1 and f == factors - 1 else {}),
                         **({"requires": {"f0": ["v0"]}} if f == 1 else {}),
                         "domain": [value(i, False) for i in range(values)] +
                                   ([] if f == factors - 1 else [value(i, True) for i in range(values, values + extra)])}
                        for f in range(factors)],
            "tests": [{"name": f"t{e}_{t}_" + text(140), "line": 1, "doc": text(260), "outcome": text(20),
                       "values": {f"f{f}": used(f"v{t % values if f == t % factors else 0}", ["static", "derived", "name"][(t + f) % 3], text)
                                  for f in range(factors) if not (factors > 1 and f == 2 and t == 0)}}
                      for t in range(3 * factors)]} for e in range(endpoints)],
        "run": {"environment": text(40), "rounds": 2, "mutants": [
            {"id": "M1", "label": text(40), "where": text(40), "caughtByExisting": [], "caughtByNew": ["new3"]}]} if with_run else None}


def main():
    folder = Path(sys.argv[1])
    for name, data in (("edge-smallest", build(lambda limit: "가", 1, 1, False)), ("edge-longest", build(long_text, 6, 8, True))):
        (folder / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
