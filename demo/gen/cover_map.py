"""커버리지맵 탭의 데이터(ref/cover-map.json)를 확인하고 site/cover-data.js로 옮긴다.
사용: python3 -I demo/gen/cover_map.py [저장소를 clone한 폴더]
폴더를 주면 적힌 커밋의 소스에서 규칙, 값, API, 테스트가 가리키는 줄이 실제로 있는지도 본다.

ref/cover-map.json은 business-rule-coverage 도구의 rule-graph.json(2026-12-29)과 온톨로지 결과의 도메인 관계를 옮긴 것이다.
한글 규칙 이름, 다음에 할 일, 동그라미 자리(pos)는 도구에 없어 따로 붙였다. order-service는 온톨로지 결과가 없어 관계를 @ManyToOne에서 읽었다."""
import json, pathlib, subprocess, sys
D = pathlib.Path(__file__).resolve().parent.parent
C = json.loads((D / "ref/cover-map.json").read_text())
bad = []
for n, p in C["projects"].items():
    A = {a["n"] for a in p["areas"]}
    for r in p["rules"]:
        if r["a"] not in A or not set(r["u"]) <= A or r["v"] not in ("S", "Ss", "T", "Ts", "F", "N", "X"): bad.append((n, r["ko"]))
        if any(e >= len(p["eps"]) for e in r["e"]) or any(e["t"] >= len(p["tests"]) for e in r["ev"]): bad.append((n, r["ko"], "번호"))
    if any(x not in A for l in p["rel"] for x in l[:2]) or any(len(q) != len(p["areas"]) for q in p["pos"].values()): bad.append((n, "관계나 자리"))
    if len(sys.argv) > 1:
        repo, cache = pathlib.Path(sys.argv[1]) / n, {}
        def lines(f):
            if f not in cache:
                q = subprocess.run(["git", "-C", str(repo), "show", f"{p['sha']}:{f}"], capture_output=True, text=True)
                cache[f] = q.stdout.splitlines() if not q.returncode else []
            return cache[f]
        L = [(r["f"], r["l"], r["ko"]) for r in p["rules"]] + [(f[1], f[2], f[0]) for a in p["areas"] for f in a["fields"]] + [(*v, k) for k, v in p["esrc"].items()] + [(t["f"], t["l"], t["n"]) for t in p["tests"] if t.get("f")] + [(f, l, "화면 입력") for f, l in p["missed"]]
        bad += [(n, *x) for x in L if not 0 < x[1] <= len(lines(x[0])) or not lines(x[0])[x[1] - 1].strip()]
        bad += [(n, f[0], "값 이름이 그 줄에 없음") for a in p["areas"] for f in a["fields"] if f[0] not in " ".join(lines(f[1])[max(0, f[2] - 1):f[2] + 6])]
        print(n, p["sha"][:7], "소스 줄", len(L))
if bad: sys.exit("\n".join(map(str, bad[:20])))
(D / "site/cover-data.js").write_text("// gen/cover_map.py가 만든 파일. 손으로 고치지 않는다.\nconst COVER = " + json.dumps(C, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n")
print("규칙", {n: len(p["rules"]) for n, p in C["projects"].items()})
