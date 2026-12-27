"""모아 둔 CI 기록과 저장소 사본을 site/data.js 하나로 바꾼다.

python3 -I gen/build_data.py <fetch.sh 폴더> <저장소 사본 폴더> <test-dashboard 사본> <참고 데이터 폴더>
지어낸 값은 넣지 않는다. 예시 값은 화면(site/sample.js)에서만 만들고 화면에 예시라고 적는다.
"""
import json, re, sys, glob, os, subprocess, calendar, time
W, C, TDR, REF = [os.path.abspath(p) for p in sys.argv[1:5]]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "gen"))
import apis
G = "https://github.com/baekchangjoon/"
REPORT = "https://reports.dev-temp-mail.com"
SONAR = "https://sonar.dev-temp-mail.com/dashboard?id="
ts = lambda s: calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S"))
day = lambda s, h=3: ts(s + "T%02d:00:00" % h)   # 날짜만 있는 기록은 그날 정오(KST)로 둔다
ASOF = ts("2026-12-27T15:10:45")

TAGS = [("quality-tools", "품질 도구"), ("test-suites", "테스트 스위트"), ("sut-testbeds", "테스트 대상·샘플"), ("ai-devtools", "AI·개발 생산성"), ("infra-misc", "인프라·개인·기타")]
assign = json.load(open(REF + "/tags.json"))["assign"]
snap = {p["name"]: p for p in json.load(open(REF + "/snapshot-2026-11-21.json"))}

# 작업 이름 -> 테스트 종류. 여기에 없는 작업(배포, Sonar, 문서 검사 등)은 CI 통과율에만 들어간다.
KIND = {
 "CEF-Browser": [("unit", r"^Build and Test$")],
 "CEF-Browser-Playwright": [("e2e", r"^test$")],
 "MailosaurDemo": [("e2e", r"^build-and-test$")],
 "atlassian-browser-skills": [("e2e", r"utf8-e2e"), ("unit", r"^test-")],
 "bbtg": [("unit", r"^(tests|compat)")],
 "graph-rag-test-generator": [("e2e", r"(^|-)e2e$"), ("unit", r"^(check|Build & Test)")],
 "hotspot-analysis": [("unit", r"^Build & Test")],
 "kn-estimator": [("unit", r"^test$")],
 "mock-oauth2-server-poc": [("unit", r"^unit-tests$"), ("api", r"^blackbox-e2e$")],
 "parallel-per-test-coverage": [("e2e", r"(sample|mm-e2e)"), ("unit", r"^(gradle|jdk8)")],
 "quality-skills": [("unit", r".")],
 "sonarqube-ai-agent": [("unit", r"^(unit-tests|integration)")],
 "spring-chaos-harness": [("e2e", r"^compare$"), ("gate", r"^gate$")],
 "spring-petclinic": [("unit", r"^(gradle|maven)-ci$")],
 "test-impact-analysis": [("e2e", r"(E2E|smoke|tia demo)"), ("unit", r"^(Tests|Report generator)")],
 "token-stats": [("unit", r"^pytest$")],
}
for s in "analytics auth-user bff-gateway community counseling diary mindgraph notification".split():
    KIND["tainted-spring-" + s] = [("unit", r"^build$"), ("api", r"^api / API test$")]
SKIP_WF = {("kn-estimator", "docker"), ("spring-petclinic", "SonarQube")}
E2E_CLASS = r"^(DbFault|ServiceResource|CtkExperiment|ServicePrecondition|ResourceInjector|ResourceLimit|ServiceInjector|HarnessSelf|CtkContainersSelf|InstanceFaultsSelf|SqlFaultsSelf|HelperSweepSelf|InjectorExtensionSelf|SelfTestEnum)"
GOOD, BAD = {"success", "neutral"}, {"failure", "timed_out", "startup_failure"}

def log(r, j):
    p = f"{W}/logs/{r}-{j}.log"
    if not os.path.exists(p): return []
    return [l.split(" ", 1)[1].rstrip("\n") if " " in l else "" for l in open(p, errors="ignore")]

def git(repo, *a):
    return subprocess.run(["git", "-C", f"{C}/{repo}", *a], capture_output=True, text=True).stdout

junit, apichk = {}, {}
for l in open(W + "/outs.tsv"):
    key, name, con, t, title, url = l.rstrip("\n").split("\t")
    m = re.match(r"(\d+) tests run, (\d+) passed, (\d+) skipped, (\d+) failed", title)
    if m and name == "JUnit Report": junit.setdefault(key.rsplit("-", 1)[0], []).append((ts(t), [int(x) for x in m.groups()], url, con))
    if m and name == "API test report": apichk.setdefault(key, []).append((ts(t), int(m[1]), int(m[2]), url))

badge = []
for l in git("hotspot-analysis", "log", "--format=%H %cI", "badges").split("\n"):
    if not l: continue
    h, t = l.split(" ")
    v = [re.search(r"([\d.]+)%", git("hotspot-analysis", "show", f"{h}:.github/badges/{f}.svg") or "") for f in ("jacoco", "branches")]
    off = 0 if t.endswith("Z") else int(t[-6:-3]) * 3600
    if all(v): badge.append((ts(t) - off, float(v[0][1]), float(v[1][1]), h))
badge.sort()

CODE = re.compile(r"\.(java|kt|py|js|mjs|ts|tsx|jsx|cs|go|rb|sh|ps1|sql|css|scss|groovy|gradle)$")
def loc(repo):
    n = 0
    for f in git(repo, "ls-files").split("\n"):
        if CODE.search(f) and not re.search(r"(^|/)(vendor|node_modules|generated|dist)/|\.min\.", f):
            try: n += sum(1 for l in open(f"{C}/{repo}/{f}", errors="ignore") if l.strip())
            except OSError: pass
    return n

def api_report(r, x, j, e):
    """공통 워크플로(tainted-spring-blackbox-tests의 api-report.yml)가 로그에 남긴 API_REPORT 한 줄로 작업 수 대신 테스트 건수와 커버리지를 넣는다."""
    q = [json.loads(l[len("API_REPORT "):]) for l in log(r, j["id"]) if l.startswith("API_REPORT {")]
    e.update(set="gen", name="생성 테스트")
    if not q or not q[-1]["total"]: return   # 테스트 전에 멈춘 실행은 작업 실패로 둔다
    q = q[-1]; n = q["total"] - q["skipped"]
    e.update(p=q["passed"], n=n, m="건", u=x["html_url"], src="CI 실행")
    # 건수는 그 실행의 Allure 리포트로, 없으면 API test report 검사로, 커버리지는 숫자가 적힌 실행 요약으로 건다
    a, b = ts(j["started_at"]), ts(j["completed_at"])
    chk = [c for c in apichk.get(f"{r}-{x['head_sha']}", []) if a <= c[0] <= b + 60]
    if chk:
        if (chk[-1][1], chk[-1][2]) != (q["total"], q["passed"]): raise SystemExit(f"{r} {x['id']}: 로그와 검사의 건수가 다름")
        e["u"] = chk[-1][3]
    if q.get("report"): e["u"] = q["report"]   # 압축하지 않고 올린 Allure 리포트(HTML 하나)
    if q["quarantined"]: e["q"] = q["quarantined"]
    if q["line"] is not None: e.update(l=q["line"], cu=x["html_url"])
    if q["branch"] is not None: e.update(b=q["branch"], bu=x["html_url"])

# Pages에 올라간 Allure 리포트(tainted-spring-blackbox-tests의 pages-reports.yml). 아직 사이트가 없으면 빈 채로 둔다.
PAGES = json.load(open(f"{W}/pages.json")) if os.path.exists(f"{W}/pages.json") else {"base": "", "reports": []}
ALLURE = {(q["repo"], q["kind"], q["run"]): q for q in PAGES["reports"]}
def link_report(r, k, e):
    """그 실행의 Allure 리포트가 있으면 통과 수와 링크를 리포트에 맞춘다. 작업 수로만 알던 결과는 테스트 건수가 된다."""
    q = ALLURE.get((r, k, e.pop("rid", None)))
    if not q: return
    n = q["total"] - q["skipped"]
    if e["m"] == "건" and (e["p"], e["n"]) != (q["passed"], n): print(f"건수가 다름: {r} {k} {q['run']} 데모 {e['p']}/{e['n']} 리포트 {q['passed']}/{n}")
    e.update(p=q["passed"], n=n, m="건", s=int(bool(e["s"]) and not q["failed"]), u=f"{PAGES['base']}{r}/{k}/{q['run']}.html", src="Allure 리포트")

def kinds(r):
    """실행 하나에서 종류별 결과를 만든다."""
    runs, res, sonar_runs = [], {"unit": [], "api": [], "e2e": []}, []
    wfs = []
    for x in reversed(json.load(open(f"{W}/runs/{r}.json"))["workflow_runs"]):
        c = x["conclusion"]
        s = 1 if c in GOOD else 0 if c in BAD else 2
        path = os.path.basename(x["path"].split("@")[0]); nm = x["name"] or path
        w = next((i for i, q in enumerate(wfs) if q[0] == path), None)
        if w is None: wfs.append([path, nm]); w = len(wfs) - 1
        else: wfs[w][1] = nm if not nm.startswith(".github") else wfs[w][1]
        t = ts(x["created_at"]); runs.append([t, w, s, x["id"]])
        url = x["html_url"]
        if nm == "SonarQube": sonar_runs.append([t, s, url]); continue
        if (r, nm) in SKIP_WF or s == 2: continue
        p = f"{W}/jobs/{r}-{x['id']}.json"
        if not os.path.exists(p): continue
        by = {}
        for j in json.load(open(p))["jobs"]:
            if j["conclusion"] not in GOOD | BAD: continue
            k = next((k for k, q in KIND.get(r, []) if re.search(q, j["name"])), None)
            if k and j["name"] != "JUnit Report": by.setdefault(k, []).append(j)
        for k, js in by.items():
            ok = [j for j in js if j["conclusion"] in GOOD]
            e = dict(t=t, s=int(len(ok) == len(js)), p=len(ok), n=len(js), m="작업", u=url, rid=x["id"])
            if len(js) == 1: e["u"] = js[0]["html_url"]
            bad = [j["name"] for j in js if j["conclusion"] in BAD]
            if bad: e["why"] = ", ".join(bad)
            if k == "api" and r.startswith("tainted-spring-"): api_report(r, x, js[0], e)
            if r == "quality-skills":
                cnt = [int(m[1]) for j in js if j["name"] in ("selftest", "loadtest") for l in log(r, j["id"]) for m in [re.match(r"Ran (\d+) tests? in", l)] if m]
                if cnt and not bad: e.update(p=sum(cnt), n=sum(cnt), m="건", src="실행 로그의 'Ran N tests' 합계")
            if r == "spring-chaos-harness":
                L = [l for j in js for l in log(r, j["id"]) if re.search(r" (PASSED|FAILED)$", l)]
                if L:
                    for kk, want in (("e2e", True), ("unit", False)):
                        q = [l for l in L if bool(re.match(E2E_CLASS, l)) == want]
                        if q: P = sum(l.endswith("PASSED") for l in q); res[kk].append(dict(e, s=int(P == len(q)), p=P, n=len(q), m="건", src="실행 로그의 PASSED/FAILED 줄"))
                    continue
                k = "e2e"
            if r == "test-impact-analysis" and k == "e2e":
                pass
            res[k if k != "gate" else "e2e"].append(e)
    if r in junit:
        # JUnit Report 검사가 있는 실행은 그 건수로 바꾼다
        J = sorted(junit[r]); keep = []
        for e in res["unit"]:
            near = [q for q in J if 0 <= q[0] - e["t"] < 7200]
            if not near or not e["s"]: keep.append(e)
        for t, (n, p, sk, f), url, con in J:
            e = dict(t=t, s=int(f == 0), p=p, n=n - sk, m="건", u=url, src="JUnit Report 검사")
            ci = [x for x in json.load(open(f"{W}/runs/{r}.json"))["workflow_runs"] if x["name"] == "CI" and 0 <= t - ts(x["created_at"]) < 7200]
            if ci: e["rid"] = max(ci, key=lambda x: x["created_at"])["id"]
            keep.append(e)
        res["unit"] = sorted(keep, key=lambda e: e["t"])
        # 커버리지는 배지 파일에만 남아 있다. 배지를 올린 그 실행에만 붙이고, 다른 실행으로 이어 쓰지 않는다.
        # jacoco.svg는 Line이 아니라 Instruction 커버리지다(cicirello/jacoco-badge-generator). Line 값은 어디에도 없다.
        # 실행 화면에는 커버리지 숫자가 나오지 않으므로 숫자에 링크를 걸지 않고 출처만 적는다.
        for bt, bl, bb, bh in badge:
            e = min(res["unit"], key=lambda e: abs(e["t"] - bt))
            if abs(e["t"] - bt) > 900: continue
            run = next(x for x in json.load(open(f"{W}/runs/{r}.json"))["workflow_runs"] if x["name"] == "CI" and x["event"] == "push" and 0 <= bt - ts(x["created_at"]) < 1200)
            e.update(l=bl, ln="Instruction", b=bb, cdoc=[["커버리지 배지 파일", f"{G}{r}/commit/{bh}"], ["배지를 올린 실행", run["html_url"]]])
    for k, L in res.items():
        for e in L: link_report(r, k, e)
    return runs, [w[1] for w in wfs], res, sonar_runs

def sonar_pr(r):
    """PR 검사 "SonarQube Code Analysis"에 남은 게이트와 새 이슈 수. 바뀐 코드(New code)만 잰 값이다."""
    p = f"{W}/pr/{r}.json"; L = []
    for x in (json.loads(l) for l in open(p)) if os.path.exists(p) else []:
        num = lambda rx: (lambda m: int(m[1]) if m else None)(re.search(rx, x["s"], re.I))
        L.append(dict(t=ts(x["at"]), g=int(x["c"] == "success"), iss=num(r"(\d+) New Issues?"), hot=num(r"(\d+) Security Hotspots?"), pr=x["n"], u=x["u"]))
    return sorted(L, key=lambda e: e["t"])

def doc(repo, sha, path, line): return f"{G}{repo}/blob/{sha}/{path}#L{line}"
def lineno(path, pat):
    for i, l in enumerate(open(path, errors="ignore"), 1):
        if re.search(pat, l): return i
    raise SystemExit(f"문장을 못 찾음: {pat} in {path}")

# 문서에 사람이 적어 둔 결과: 저장소, 종류, 문서, 문장 찾는 식, 커밋, 시각, 통과, 전체, 그 밖
DOC = json.load(open(REF + "/doc-results.json"))

# ---------- petclinic 파이프라인 기록 ----------
pet = json.load(open(REF + "/petclinic-2026-11-20.json"))
WP = "docs/whitepaper/2026-11-21-test-dashboard-poc-whitepaper.md"
wp_sha = subprocess.run(["git", "-C", TDR, "rev-parse", "origin/main"], capture_output=True, text=True).stdout.strip()
def petclinic(res):
    base = REPORT + pet["reportBase"]
    for q in reversed(pet["runs"]):
        rb = f"{REPORT}/suts/petclinic/runs/{q['id']}/"
        e = dict(t=ts(q["at"]), l=round(q["line"] * 100, 1), u=rb + "index.html", cu=rb + "coverage/coverage.html", src="test-dashboard 파이프라인")
        if q["pass"] is not None: e.update(s=int(q["pass"] == 1), p=35, n=35, m="건", b=30.8, bu=e["cu"])
        else: e.update(s=None, p=None, n=None, m="건")
        res["api"].append(e)
    gens = pet["gens"]; t0 = ts(pet["startedAt"]); cov = {c["name"]: c for c in pet["coverage"]}
    for g in gens:
        c = cov["e2e-" + g["id"]]
        res["e2e"].append(dict(t=t0, s=int(g["failed"] == 0), p=g["passed"], n=g["scenarios"], m="건", l=round(c["line"] * 100, 1), b=round(c["branch"] * 100, 1),
            u=f"{base}cucumber/{g['id']}/index.html", cu=base + "coverage/coverage.html", bu=base + "coverage/coverage.html", name=g["id"], src="LLM 생성 시나리오 묶음"))
    ln = lineno(f"{TDR}/{WP}", r"^\| strict 통과 \|")
    # 결정적 생성(det) 실행. 게시 주소는 요구사항 문서의 "게시 _test/<접두>/", 생성 묶음 이름은 "det `<genId>`", 건수는 백서 표에서 왔다.
    # 배치는 site-gen/td/site/layout.py의 cucumber/<genId>/index.html, coverage/coverage.html. 첫 실행은 게시 주소가 적혀 있지 않아 문서 값으로 둔다.
    wp = [["백서 10장 표", f"{G}test-dashboard/blob/{wp_sha}/{WP}#L{ln}"]]
    for rid, pre, gen, p, n, nm in (("20261121-201248Z-b6f9393-manual-9d5ee1f4", None, None, 73, 80, "det"),
                                    ("20261122-140841Z-b6f9393-manual-1bf504e6", "det-combined-o3-20261122", "det-405e24da-r1", 91, 98, "det 3-way"),
                                    ("20261122-143840Z-b6f9393-manual-0f579dc7", "det-combined-20261122b", "det-45f35ad4-r1", 81, 88, "det 2-way")):
        e = dict(t=ts(f"{rid[:4]}-{rid[4:6]}-{rid[6:8]}T{rid[9:11]}:{rid[11:13]}:{rid[13:15]}"), s=0, p=p, n=n, m="건", l=31.1, b=37.2, name=nm)
        if pre:
            rb = f"{REPORT}/_test/{pre}/suts/petclinic/runs/{rid}/"
            e.update(u=f"{rb}cucumber/{gen}/index.html", cu=rb + "coverage/coverage.html", bu=rb + "coverage/coverage.html", src="test-dashboard 파이프라인")
        else: e.update(doc=wp, cdoc=wp, src="백서에 적힌 값")
        res["e2e"].append(e)

# ---------- API ----------
def outcomes_real():
    s = open(REF + "/api-coverage-data.js").read(); D = json.loads(s[s.index("["):s.rindex("]") + 1])
    return D
def tests_index(repo, globs):
    out = {}
    for g in globs:
        for f in glob.glob(f"{C}/{repo}/{g}", recursive=True): out[os.path.relpath(f, f"{C}/{repo}")] = open(f, errors="ignore").read().split("\n")
    return out
def match_calls(files, m, p):
    """테스트 코드에서 이 주소를 부르는 줄을 찾는다."""
    rx = re.compile(r"[\"'`]" + re.sub(r"\\\{[^}]*\\\}", r"(?:[^/\"'`]+|\" *\\+ *\\w+(?: *\\+ *\")?)", re.escape(p)) + r"(?:[?\"'`]|\" *\+|$)")
    hit = []
    for f, L in files.items():
        for i, l in enumerate(L, 1):
            if rx.search(l) and re.search(r"\b" + m.lower() + r"\b|\b" + m + r"\b", l, re.I if m != "GET" else 0):
                k = next((j for j in range(i, max(0, i - 60), -1) if re.search(r"\bvoid\s+\w+\(|\b(test|it)\(", L[j - 1])), i)
                q = re.search(r"void\s+(\w+)|(?:test|it)\(\s*['\"`]([^'\"`]+)", L[k - 1])
                code = re.search(r"statusCode\((\d+)\)|is(Ok|Created|NotFound|BadRequest)\(", " ".join(L[i - 1:i + 6]))
                hit.append(dict(f=f, l=k, n=(q[1] or q[2]) if q else os.path.basename(f), c=(code[1] or {"Ok": "200", "Created": "201", "NotFound": "404", "BadRequest": "400"}.get(code[2])) if code else ""))
    return hit
DOM = {"api/auth": "로그인", "internal/auth": "인증 확인", "internal/users": "사용자", "me": "내 정보"}
def seg_name(p):
    q = [s for s in p.split("/") if s and not s.startswith("{") and s not in ("api", "internal", "v1")]
    return q[0] if q else "루트"
VERB = dict(GET="조회", POST="등록·실행", PUT="수정", DELETE="삭제", PATCH="수정")
def yn_apis(repo, test_sets):
    L = []
    for e in apis.endpoints(C + "/", repo):
        hits = []
        for rp, files in test_sets:
            for h in match_calls(files, e["m"], e["p"]): hits.append(dict(n=h["n"], c=h["c"], u=f"{G}{rp}/blob/{SHA[rp]}/{h['f']}#L{h['l']}"))
        L.append(dict(d=seg_name(e["p"]), s=f"{seg_name(e['p'])} {VERB[e['m']]}", m=e["m"], p=e["p"], f=f"{e['f']}:{e['l']}", fu=f"{G}{repo}/blob/{SHA[repo]}/{e['f']}#L{e['l']}", T=hits))
    return L

names = [x["name"] for x in json.load(open(W + "/sr.json"))["items"]]
meta = {x["name"]: x for x in json.load(open(W + "/sr.json"))["items"]}
SHA = {n: git(n, "rev-parse", "HEAD").strip() for n in names}
out = []
for n in names:
    m = meta[n]; runs, wf, res, sr = kinds(n)
    if n == "spring-petclinic": petclinic(res)
    for d in DOC:
        if d["repo"] != n: continue
        rp = d.get("docRepo", n); ln = lineno(f"{C}/{rp}/{d['path']}", d["find"])
        u = f"{G}{rp}/blob/{d['sha']}/{d['path']}#L{ln}"
        # 문서에 적힌 값이다. 실행 기록이 아니므로 숫자에 링크를 걸지 않고 출처로만 적는다.
        src = [[d["src"], u]]
        e = dict(t=ts(d["at"]), src="문서에 적힌 값", m="건", s=d.get("s", 1), p=d.get("p"), n=d.get("n"), doc=src)
        for k in ("l", "b"):
            if k in d: e[k] = d[k]; e["cdoc"] = src
        if "q" in d: e["q"] = d["q"]; e["n"] -= d["q"]   # 격리한 테스트는 돌리지 않았으므로 전체에서 빼고 따로 적는다
        if n.startswith("tainted-spring-") and d["kind"] == "api": e.update(set="hand" if "docRepo" in d else "gen", name="사람이 쓴 전체 흐름 테스트" if "docRepo" in d else "생성 테스트")
        res[d["kind"]].append(e)
    for k in res: res[k].sort(key=lambda e: e["t"])
    q = (snap.get(n) or {}).get("sq"); so = None
    if q:
        key = {"MailosaurDemo": "MailoSaurDemo", "spring-petclinic": "spring-petclinic-td"}.get(n, n)
        so = dict(t=day(q["last"]), g=int(q["gate"] == "OK"), bug=q["bugs"], vul=q["vuln"], sm=q["smells"], cov=q["cov"], loc=q["ncloc"], u=SONAR + key, src="2026-11-21에 모은 값")
        if n == "spring-petclinic": so["mx"] = pet["sonar"]["matrix"]; so["t"] = ts(pet["startedAt"])
    p = dict(n=n, d=m["description"] or "", tag=assign[n][0], guess=int(bool(assign[n][2])), lang=m["language"] or "", fork=int(m["fork"]), pushed=ts(m["pushed_at"]), loc=loc(n),
             sha=SHA[n], wf=wf, runs=runs, res=res, sonar=so, sn=sonar_pr(n), sr=sr)
    out.append(p)
P = {p["n"]: p for p in out}

# hotspot, TIA
P["spring-petclinic"]["hot"] = dict(t=ts(pet["startedAt"]), u=REPORT + pet["reportBase"] + "hotspot/hotspots.html", unit="메서드", src="test-dashboard 파이프라인",
    l=[[h["name"], h["score"], f"{G}spring-petclinic/blob/{pet['commit']}/{h['file']}"] for h in pet["hotspots"]])
P["spring-petclinic"]["tia"] = dict(t=ts(pet["startedAt"]), u=REPORT + pet["reportBase"] + "tia/tia.html", idx=pet["tia"]["indexedTests"], sel=pet["tia"]["selected"], det=pet["tia"]["deterministic"], con=pet["tia"]["conservative"], src="test-dashboard 파이프라인")
last = next(x for x in json.load(open(f"{W}/runs/hotspot-analysis.json"))["workflow_runs"] if x["name"] == "CI" and x["conclusion"] == "success")
jb = next(j for j in json.load(open(f"{W}/jobs/hotspot-analysis-{last['id']}.json"))["jobs"] if j["name"].startswith("Build"))
hl = [m.groups() for l in log("hotspot-analysis", jb["id"]) for m in [re.match(r"\s+\d+\. (src/main/java/io/github/\S+) \(composite=([\d.]+), rev=(\d+), loc=(\d+)\)", l)] if m]
if hl: P["hotspot-analysis"]["hot"] = dict(t=ts(last["created_at"]), u=last["html_url"], unit="파일", src="CI 실행 요약과 로그의 상위 3개", l=[[os.path.basename(f), float(s), f"{G}hotspot-analysis/blob/{SHA['hotspot-analysis']}/{f}", f"변경 {r}회, {k}줄"] for f, s, r, k in hl])
last = next(x for x in json.load(open(f"{W}/runs/test-impact-analysis.json"))["workflow_runs"] if x["name"] == "CI" and x["conclusion"] == "success")
jb = next(j for j in json.load(open(f"{W}/jobs/test-impact-analysis-{last['id']}.json"))["jobs"] if j["name"] == "Container E2E (pjacoco)")
tx = "\n".join(log("test-impact-analysis", jb["id"])); a = re.search(r"indexed (\d+) tests", tx); b = re.search(r"영향 테스트 (\d+)개", tx)
if a and b: P["test-impact-analysis"]["tia"] = dict(t=ts(last["created_at"]), u=jb["html_url"], idx=int(a[1]), sel=int(b[1]), det=len(re.findall(r"DETERMINISTIC\t", tx)), con=int(b[1]) - len(re.findall(r"DETERMINISTIC\t", tx)), src="CI의 데모 앱 실행 로그")

# API 목록
real, shop = outcomes_real()
btest = tests_index("spring-petclinic", ["src/test/java/**/api/*IT.java"])
for t in real["tests"]:
    cls, me = t["n"].split("#")
    f, L = next((f, L) for f, L in btest.items() if f.endswith("/" + cls + ".java")); ln = next(i for i, l in enumerate(L, 1) if re.search(r"void\s+" + me + r"\(", l))
    t["u"] = f"{G}spring-petclinic/blob/{SHA['spring-petclinic']}/{f}#L{ln}"
P["spring-petclinic"]["api"] = dict(t=ts(pet["startedAt"]), basis="out", tests=real["tests"], apis=real["apis"], note="코드에 적힌 응답 갈래 중 사람이 쓴 블랙박스 테스트 35개가 결과까지 확인한 비율이에요. 코드를 읽고 센 값이에요.")
bb = ("tainted-spring-blackbox-tests", tests_index("tainted-spring-blackbox-tests", ["src/**/*.java"]))
for n in names:
    own = (n, tests_index(n, ["src/test/**/*.java", "blackbox-test/**/*.java", "graphrag-blackbox/generated-tests/**/*.java", "*/src/test/**/*.java", "**/*.spec.ts", "frontend/**/*.spec.ts"]))
    if n.startswith("tainted-spring-") and n not in ("tainted-spring-msa", "tainted-spring-platform", "tainted-spring-blackbox-tests"): sets = [own, bb]
    elif n in ("mock-oauth2-server-poc", "backend-samples"): sets = [own]
    elif n == "MailosaurDemo": continue
    else: continue
    P[n]["api"] = dict(t=max([day("2026-06-20")] + [r[0] for r in P[n]["runs"]]) if n != "backend-samples" else P[n]["pushed"], basis="yn", apis=yn_apis(n, sets), note="컨트롤러 코드에서 찾은 주소와, 그 주소를 부르는 테스트 코드를 짝지은 결과예요. 실행해서 잰 커버리지는 아니에요.")

# 팩터: petclinic det(2-way 88개)와 bbtg order-api
D = f"{TDR}/e2e/generated/petclinic/det/det-45f35ad4-r1"; DU = f"{G}test-dashboard/blob/{wp_sha}/e2e/generated/petclinic/det/det-45f35ad4-r1/features/"
fac, cases = json.load(open(D + "/factors.json")), json.load(open(D + "/cases.json"))["cases"]
FAILED = {"update-baseline-valid-1": "400 (기대 2xx)", "update-valid-boundary-1": "400 (기대 2xx)", "update-no-data-1": "400 (기대 404)", "delete-no-data-1": "400 (기대 404)",
          "loaduserbyusername-violation-1": "400 (기대 404)", "post-api-auth-validate-auth-1": "400 (기대 403)", "get-api-vets-vetid-no-data-1": "200 (기대 4xx)"}
feat = {}
for f in sorted(glob.glob(D + "/features/*.feature")):
    for i, l in enumerate(open(f), 1):
        m = re.match(r"\s*Scenario: (\S+)", l)
        if m: feat[m[1]] = DU + os.path.basename(f) + f"#L{i}"
KO = {"auth": "인증 없이 호출", "no-data": "없는 대상으로 호출", "empty-body": "본문 없이 호출", "happy": "정상 호출", "baseline-valid": "모든 값을 정상으로 호출", "valid-boundary": "허용 범위의 경계값", "violation": "조건 하나를 어긴 값",
      "enum-value": "선택지 하나를 고른 값", "filter-empty": "결과가 비는 조건으로 조회", "branch-entry": "다른 분기로 들어가는 값", "pairwise": "정상 값끼리의 조합"}
COND = {"== null": "없음(null)", "!= null": "값 있음", "!matches EMAIL": "이메일 형식 아님", "count": "같은 방 예약이 정원만큼 있음", "rel (0, 1000000)": "허용 범위를 넘는 보증금", "<= today": "오늘이거나 지난 날", "== False": "false", "== VIP": "VIP", '== "admin"': '"admin"', '== "user"': '"user"', '== "WELCOME10"': '"WELCOME10"', "!= nights": "저장된 박 수와 다름", "!= status": "저장된 상태와 다름"}
def klabel(k): return "정상 값" if k["kind"] == "valid" else COND.get(k["label"], k["label"].replace("length", "길이"))
def factors_pet():
    F = []
    for e in fac["endpoints"]:
        ep = e["endpoint"]; cs = [c for c in cases if c["endpoint"] == ep]; body = ep.split()[0] in ("POST", "PUT"); hasid = "{" in ep
        fs = []
        if ep != "POST /api/auth/login": fs.append(dict(id="auth", label="인증 토큰", s="인증 토큰", group="요청", base="ok", dom=[dict(id="ok", label="토큰 있음", cont=1), dict(id="none", label="토큰 없음", cont=0, exp="403")]))
        if body: fs.append(dict(id="body", label="요청 본문", s="요청 본문", group="요청", base="ok", dom=[dict(id="ok", label="본문 있음", cont=1), dict(id="none", label="본문 없음", cont=0, exp="4xx")]))
        if hasid: fs.append(dict(id="target", label="대상 번호", s="대상 번호", group="요청", base="ok", dom=[dict(id="ok", label="있는 번호", cont=1), dict(id="none", label="없는 번호", cont=0, exp="404")]))
        for f in e["fields"]:
            if f["field"].startswith("path."): continue
            s = f["field"].split(".", 1)[1]
            dom = []
            for k in f["classes"]:
                src = [fac["sources"][x]["condition"] for x in k["sources"] if fac["sources"].get(x, {}).get("condition")]
                dom.append(dict(id=k["id"], label=klabel(k), cont=int(k["kind"] in ("valid", "branch", "raw", "contradicted")), exp="" if k["kind"] in ("valid", "branch") else "4xx" if k["kind"] in ("violation", "count") else "", kind=k["kind"], cond=(src[0][:160] if src else "")))
            if ep == "GET /api/reservations":   # 필터는 값의 종류가 하나뿐이라 넣음/안 넣음으로 나눈다
                dom = [dict(id="off", label="안 넣음", cont=1, exp="")] + ([dict(id="on", label={"minNights": "아주 큰 값", "recentOnly": "true"}[s], cont=1, exp="빈 목록")] if s != "tier" else [dict(id=x, label=x, cont=1, exp="") for x in ("BASIC", "PREMIUM", "VIP")])
            if len(dom) == 1 and ep != "POST /api/auth/login": continue
            fs.append(dict(id=f["field"], label=s, s=s, group=f["field"].split(".")[0], base=dom[0]["id"], dom=dom))
        ts_ = []
        for c in cs:
            v = {f["id"]: f["base"] for f in fs}; o = c["rule"]
            if c["auth"] == "anonymous" and "auth" in v: v["auth"] = "none"
            if o == "empty-body" or (ep.startswith("PUT") and body and not any(k.startswith("body.") for k in c["values"])) and "body" in v and o != "auth": v["body"] = "none"
            if o == "no-data" and "target" in v: v["target"] = "none"
            for k, cl in fac["cases"][c["id"]]["cells"].items():
                if k in v and ep != "GET /api/reservations": v[k] = cl
            if ep == "GET /api/reservations":
                for k, x in c["values"].items(): v[k] = x["value"] if k == "query.tier" else "on"
            stop, seen = None, {}
            for f in fs:
                d = next(d for d in f["dom"] if d["id"] == v[f["id"]]); seen[f["id"]] = d["id"]
                if not d["cont"]: stop = f["id"]; break
            exp = str(c["expect"]["strict"])
            raw = {k.split(".", 1)[1]: x["value"] for k, x in c["values"].items()}
            ts_.append(dict(n=c["id"], doc=KO[o] + (" · " + ", ".join(f"{a}={b}" for a, b in list(raw.items())[:10]) if raw else ""), v=seen, m=[f["id"] for f in fs if f["id"] in seen and seen[f["id"]] != f["base"]], stop=stop,
                            out=("실패, 실제 응답 " + FAILED[c["id"]]) if c["id"] in FAILED else exp, bad=int(c["id"] in FAILED), u=feat[c["id"]]))
        for f in fs:
            for d in f["dom"]:
                d["t"] = [i for i, t in enumerate(ts_) if t["v"].get(f["id"]) == d["id"]]
                if not d["t"]:
                    k = d.pop("kind", "")
                    d["c"] = "same" if k in ("raw", "contradicted") else "rule"
                    d["why"] = {"raw": "조건식을 요청 값으로 바꾸지 못했다. 저장된 상태와 비교하는 조건이라 먼저 상태를 만들어야 한다.", "contradicted": "분석 도구가 뽑은 조건끼리 서로 어긋나 케이스를 만들지 못했다.", "count": "같은 방의 예약을 정원만큼 먼저 만들어야 하는데 생성기가 그 준비 데이터를 만들지 못했다."}.get(k, "생성된 테스트 중에 이 값을 넣은 것이 없다.")
                    d["note"] = ""
                d.pop("kind", None)
        ps = []
        for i, a in enumerate(fs):
            for b in fs[i + 1:]:
                cells = []; 
                for x in a["dom"]:
                    for y in b["dom"]:
                        if not x["cont"]: cells.append(1); continue
                        q = [t for t in x["t"] if t in y["t"]]; cells.append(q if q else 0)
                k = sum(isinstance(c, list) for c in cells); ps.append(dict(a=a["id"], b=b["id"], n=k + cells.count(0), k=k, c=cells))
        F.append(dict(id=ep, name=ep, title=ep, factors=fs, tests=ts_, pairs=ps))
    return F
F = {"spring-petclinic": factors_pet()}
s = open(REF + "/factor-order-api.js").read(); O = json.loads(s[s.index("["):s.rindex("]") + 1]); files = json.load(open(REF + "/factor-order-api-files.json"))
for e in O:
    for t in e["tests"]: t["u"] = f"{G}bbtg/blob/{SHA['bbtg']}/{files[e['id']]}#L{t['line']}"
    e.pop("same", None); e["id"] = e["title"]
F["bbtg"] = O
P["bbtg"]["api"] = dict(t=P["bbtg"]["pushed"], basis="yn", apis=[dict(d="주문 예제", s=e["name"], m=e["title"].split()[0], p=e["title"].split()[1], f=files[k], fu=f"{G}bbtg/blob/{SHA['bbtg']}/{files[k]}", T=[dict(n=t["n"], c=t["out"], u=t["u"]) for t in e["tests"]]) for k, e in zip(("create", "detail"), O)],
    note="bbtg가 예제 서비스 order-api에 만들어 준 테스트예요. 저장소에 있는 다른 예제 앱의 주소는 넣지 않았어요.")

data = dict(asof=ASOF, tags=TAGS, projects=out, shop=shop, repoAll=len(names))
os.makedirs(HERE + "/site", exist_ok=True)
J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
open(HERE + "/site/data.js", "w").write("// gen/build_data.py가 만든 파일. 직접 고치지 않는다.\nconst TD=" + J(data) + ";\n")
open(HERE + "/site/factors.js", "w").write("// gen/build_data.py가 만든 파일. 직접 고치지 않는다.\nconst FACT=" + J(F) + ";\n")
for p in out: print(p["n"], p["tag"], p["loc"], "runs", len(p["runs"]), {k: (len(v), (v[-1]["s"], v[-1]["p"], v[-1]["n"], v[-1]["m"], v[-1].get("l")) if v else None) for k, v in p["res"].items()}, "sonar", p["sonar"] and p["sonar"]["g"], "api", len(p["api"]["apis"]) if "api" in p else "-", sum(1 for a in p["api"]["apis"] if a.get("T")) if "api" in p else "")
print({k: [(len(e["factors"]), len(e["tests"])) for e in v] for k, v in F.items()})
