"""API 탭의 팩터 조합 데이터(site/factor-sets.js)를 만든다.
사용: python3 -I demo/gen/factor_sets.py [저장소를 clone한 폴더] [--new 팩터 결과 폴더]

팩터를 뽑은 테스트의 묶음마다 이름, 커밋, 날짜를 ref/factor-sets.json에 적는다. 첫 묶음이 기본 화면이다.
- from이 있는 묶음: ref/factor-pages/<from>/의 factors.json과 meta.json에서 계산한다. extract-factors 스킬로 만든 결과이고
  feat/factor-page 브랜치의 pipeline/factor-page.sh가 factor-page/generated/<과제>/에 저장하는 파일과 같다.
  새로 뽑았으면 --new에 그 generated 폴더를 주면 ref의 사본부터 바꾼다.
- from이 없는 묶음: site/factors.js(build_data.py가 만든 파일)를 그대로 쓰고 여기서는 이름과 날짜만 붙인다.
clone한 폴더를 주면 적힌 커밋의 소스에서 값과 테스트가 가리키는 줄이 실제로 있는지 본다.
값을 세는 규칙은 site-gen/td/factor_page.py의 derive와 같다."""
import argparse, itertools, json, pathlib, re, shutil, subprocess, sys
from datetime import datetime

D = pathlib.Path(__file__).resolve().parent.parent
opt = argparse.ArgumentParser(); opt.add_argument("repos", nargs="?"); opt.add_argument("--new"); opt = opt.parse_args()
js = lambda name: json.loads(re.search(r"=\s*(\{.*\});?\s*$", (D / "site" / name).read_text(), re.S)[1])
TD, FACT, SETS = js("data.js"), js("factors.js"), json.loads((D / "ref/factor-sets.json").read_text())
API = {p["n"]: [f"{a['m']} {a['p']}" for a in p["api"]["apis"]] for p in TD["projects"] if p.get("api")}
stamp = lambda day: int(datetime.fromisoformat(day + "T12:00:00+09:00").timestamp())
bad = []

def walk(test, factors):
    """테스트가 지나간 값과 요청이 끝난 팩터."""
    seen, used = {}, test["values"]
    for f in factors:
        u = used.get(f["id"])
        if u is None or any(used.get(k, {}).get("value") not in ok for k, ok in f.get("requires", {}).items()): continue
        seen[f["id"]] = u["value"]
        if not next(v for v in f["values"] if v["id"] == u["value"])["continues"]: return seen, f["id"]
    return seen, None

def baseline(f, walks):
    n = {v["id"]: sum(w.get(f["id"]) == v["id"] for w in walks) for v in f["values"]}; go = [v["id"] for v in f["values"] if v["continues"]]
    return max([i for i in go if n[i]] or [i for i in n if n[i]] or go or list(n), key=n.get)

def pairs(factors, walks):
    out = []
    for a, b in itertools.combinations([f for f in factors if not f.get("unknownDomain")], 2):
        hit = {}
        for i, w in enumerate(walks):
            if a["id"] in w and b["id"] in w: hit.setdefault((w[a["id"]], w[b["id"]]), []).append(i)
        c = [3 if x["id"] not in b.get("requires", {}).get(a["id"], [x["id"]]) or y["id"] not in a.get("requires", {}).get(b["id"], [y["id"]])
             else 1 if not (x["continues"] and y["continues"]) else hit.get((x["id"], y["id"]), 0) for x in a["values"] for y in b["values"]]
        out.append(dict(a=a["id"], b=b["id"], c=c))
    return out

def endpoint(e, link):
    F = e["factors"]; got = [walk(t, F) for t in e["tests"]]; W = [w for w, _ in got]; base = {f["id"]: baseline(f, W) for f in F}
    def value(f, v):
        m, t = v.get("missing"), [i for i, w in enumerate(W) if w.get(f["id"]) == v["id"]]
        d = dict(id=v["id"], label=v["label"], cont=int(v["continues"]), u=link(v["at"]), t=t)
        if m:   # 기대하는 응답은 짧은 상태 코드만 그림에 쓰고, 근거까지 적힌 글은 want에 둔다
            s = re.split(r"[.,] ", m["expect"])[0]
            d |= {k: x for k, x in dict(exp=s if re.match(r"\d(\d\d|xx)", s) else "", c=m.get("verdict", ""), why=m["why"], want=m["expect"], ask=m.get("request", ""), guess=m.get("predicted", ""), note=m.get("actual", "")).items() if x}
        else:
            d |= dict(exp=v.get("outcome", "")) if v.get("outcome") else {}
            if not t: d["cut"] = 1   # 넣은 테스트는 있지만 그 앞에서 요청이 끝났다
        return d
    return dict(id=e["title"], name=e["name"], title=e["title"], u=link(e["at"]),
        factors=[dict(id=f["id"], label=f["label"], s=f["short"], base=base[f["id"]], dom=[value(f, v) for v in f["values"]], **({"unk": 1} if f.get("unknownDomain") else {}), **({"req": f["requires"]} if f.get("requires") else {})) for f in F],
        tests=[dict(n=t["name"], doc=t.get("doc", ""), v=w, m=[k for k, x in w.items() if x != base[k]], stop=stop, out=t["outcome"], u=link(t["at"]),
                    ev={k: [link(t["values"][k]["at"]), t["values"][k]["how"]] for k in w}) for t, (w, stop) in zip(e["tests"], got)],
        pairs=pairs(F, W))

def places(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "at" and isinstance(v, str): yield v
            else: yield from places(v)
    elif isinstance(o, list):
        for v in o: yield from places(v)

def check(name, data, sha):
    repo, cache = pathlib.Path(opt.repos) / name, {}
    for at in sorted(set(places(data))):
        f, a, *b = re.fullmatch(r"(.+?):(\d+)(?:-(\d+))?", at).groups()
        if f not in cache: cache[f] = subprocess.run(["git", "-C", str(repo), "show", f"{sha}:{f}"], capture_output=True, text=True).stdout.splitlines()
        if not 0 < int(a) <= len(cache[f]) or not cache[f][int(a) - 1].strip(): bad.append((name, at, "줄이 없음"))
    print(name, sha[:7], "소스 줄", len(set(places(data))))

out = {}
for n, sets in SETS.items():
    for s in sets:
        if s.get("from"):
            ref = D / "ref/factor-pages" / s["from"]
            if opt.new:
                ref.mkdir(parents=True, exist_ok=True)
                for f in ("factors.json", "meta.json"): shutil.copy(pathlib.Path(opt.new) / s["from"] / f, ref / f)
            data, meta = (json.loads((ref / f).read_text()) for f in ("factors.json", "meta.json"))
            s |= dict(sha=meta["commit"], day=meta["savedOn"], read=int(not data["probe"]["ran"])); link = lambda at, r=s["repo"], c=meta["commit"]: f"https://github.com/{r}/blob/{c}/" + re.sub(r":(\d+)(?:-(\d+))?$", lambda m: f"#L{m[1]}" + (f"-L{m[2]}" if m[2] else ""), at)
            s["list"] = [endpoint(e, link) for e in data["endpoints"]]; L = s["list"]
            if opt.repos: check(n, data, meta["commit"])
        else: L = FACT[n]
        if "run" in s:   # 이 테스트를 돌린 실행 기록
            r = next(e for e in next(p for p in TD["projects"] if p["n"] == n)["res"]["e2e"] if e.get("name") == s["run"]); s["run"] = dict(t=r["t"], p=r["p"], n=r["n"], u=r["u"])
        s["n"] = len({re.sub(r"#L.*", "", t["u"]) + "#" + re.sub(r"[\s(\[].*", "", t["n"]) if s.get("from") else (e["id"], t["n"]) for e in L for t in e["tests"]})
        s["t"] = stamp(s.pop("day")); s.pop("from", None)
        bad += [(n, s["k"], e["id"], "API 목록에 없음") for e in L if e["id"] not in API[n]]
        print(n, s["name"], "API", len(L), "테스트", s["n"], "값", sum(len(f["dom"]) for e in L for f in e["factors"]))
    out[n] = sets
if bad: sys.exit("\n".join(map(str, bad[:20])))
(D / "site/factor-sets.js").write_text("// gen/factor_sets.py가 만든 파일. 손으로 고치지 않는다.\nconst FSETS = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n")
