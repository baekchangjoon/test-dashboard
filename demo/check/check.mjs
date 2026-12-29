// node check/check.mjs : 요청 항목별로 눌러 보고, 링크와 숫자가 데이터와 맞는지 본다.
import {open, go, tick} from "./dom.mjs";
let bad = 0, n = 0; const t = (name, ok, more = "") => { n++; if (!ok) { bad++; console.log("✕", name, more); } else console.log("✓", name, more); };
const errs = [], w = await open(1280, "", errs), d = w.document, $ = s => d.querySelector(s), $$ = s => [...d.querySelectorAll(s)], ev = s => w.eval(s);
const click = async (e, o = {}) => { const k = new w.MouseEvent("click", {bubbles: true, cancelable: true, ...o}); e.dispatchEvent(k); await tick(w); };
const back = async () => { w.history.back(); await tick(w, 40); };
const P = ev("PJ.length");

/* 첫 페이지 */
t("칸이 과제 수만큼 있다", $$(".cell").length === P && P === 34, `${$$(".cell").length}`);
t("아래 목록도 과제 수만큼 있다", $$("#now .row[data-p]").length === P);
t("칸마다 결과 글이 있다", $$(".cell b").every(b => /(Unit|API|E2E|Sonar|CI) (실패|통과)|기록 없음|기간 내 실행 없음/.test(b.textContent)));
await click($('.cat[data-cat="sut-testbeds"] .cells')); t("분류의 빈 곳을 누르면 아래 목록으로 간다", w.__into === "g-sut-testbeds" && $("#g-sut-testbeds").classList.contains("on") && d.activeElement.id === "g-sut-testbeds" && w.location.hash === "");
await click($('.cell[href="#p-spring-petclinic"] .nm')); t("칸을 누르면 과제 상세로 간다", w.location.hash === "#p-spring-petclinic" && $("h1").textContent === "spring-petclinic");
await back(); t("뒤로 가면 첫 페이지", $("h1").textContent === "품질 현황");
t("'크기로 보기'라는 이름이 없다", !/크기로 보기/.test(d.body.textContent)); t("분류마다 트리맵 단추가 있다", $$(".cat header .btn").length === 5 && $$(".cat header .btn").every(b => /트리맵/.test(b.textContent)));
await click($('.cat[data-cat="quality-tools"] .btn')); t("트리맵으로 간다", w.location.hash === "#t-quality-tools" && $$("#map a").length === ev('PJ.filter(p=>p.tag==="quality-tools").length'));
t("트리맵 아래에 그 분류 과제가 있다", $$(".row[data-p]").length === $$("#map a").length);
{ const e = $$("#map a").map(a => [+a.style.left.slice(0, -2), +a.style.top.slice(0, -2), +a.style.width.slice(0, -2), +a.style.height.slice(0, -2)]); t("트리맵 칸이 겹치거나 넘치지 않는다", e.every((a, i) => a[0] >= 0 && a[0] + a[2] <= 1201 && e.every((b, j) => i === j || a[0] + a[2] <= b[0] + .5 || b[0] + b[2] <= a[0] + .5 || a[1] + a[3] <= b[1] + .5 || b[1] + b[3] <= a[1] + .5))); }

/* 한눈에 */
await go(w, "#p-spring-petclinic"); const H = () => $$("#tab h2").map(h => h.textContent).join("|");
t("한눈에 순서", H() === "Unit test|API test|E2E test|Sonar|Hotspot|Test impact analysis", H());
const box = k => $(`[data-kind=${k}]`).textContent.replace(/\s+/g, " ");
t("API 값", /100%.*35 \/ 35.*35 \/ 0.*41\.5%.*30\.8%/.test(box("api"))); t("E2E 값", /92%.*81 \/ 88.*81 \/ 7.*31\.1%.*37\.2%/.test(box("e2e")));
t("Sonar New code와 Overall", /New code.*Overall.*Gate.*Bug2.*Vulnerability18.*Code smell69/.test($("#sonar").textContent));
const naked = () => { const r = d.createTreeWalker($("#tab"), 4), o = []; let x; while (x = r.nextNode()) if (/^\s*\d[\d,.]*%?( \/ [\d,.]+)?\s*$/.test(x.data) && !x.parentElement.closest("a,.ex,.tia,svg,.src,.mut,.norep")) o.push(x.data.trim()); return o; };
let nk = 0; for (const p of ev("PJ.map(p=>p.n)")) for (const s of ["", "--quality"]) { await go(w, `#p-${p}${s}`); nk += naked().length; } t("링크가 없는 결과 숫자는 리포트 없음으로 표시된다", nk === 0, `${nk}개 빠짐`);

/* hotspot-analysis의 배지 값은 Instruction 커버리지다. Line이라고 부르지 않는다. */
{ const rows = async h => { await go(w, h); return $("#tab").textContent.replace(/\s+/g, " "); }, a = await rows("#p-hotspot-analysis"), b = await rows("#p-hotspot-analysis--trend"), q = await rows("#p-hotspot-analysis--quality"), y = await rows("#p-spring-petclinic");
  t("Instruction 커버리지를 Line으로 적지 않는다", /Line coverage ?기록 없음/.test(a) && /Instruction coverage ?93\.6%/.test(a) && /Instruction 93\.6%/.test(b) && !/Line \d/.test(b) && /Instruction ?93\.6%/.test(q) && /Line coverage ?\d/.test(y) && !/Instruction/.test(y)); }

/* tainted-spring 서비스 8개: main의 CI가 남긴 생성 API 테스트 결과 */
{ const S = ev("PJ.filter(p=>p.res.api.some(e=>e.set==='gen'&&e.u)).map(p=>p.n)"), wrong = []; let sum = 0;
  for (const n of S) { const e = ev(`byName["${n}"].res.api.filter(e=>e.u).at(-1)`); sum += e.p; await go(w, "#p-" + n); const b = $("[data-kind=api]"), x = b.textContent.replace(/\s+/g, " "), U = [...b.querySelectorAll("a.num")].map(a => a.getAttribute("href"));
    if (!x.includes(`${e.p} / ${e.n}`) || !x.includes(`${e.l}%`) || b.querySelector(".norep,.norepbox") || !(/\/artifacts\/\d+$/.test(U[0]) || U[0].startsWith(`https://baekchangjoon.github.io/tainted-spring-blackbox-tests/${n}/api/`)) || !U.every(u => new RegExp(`/${n}/(actions/runs/\\d+(/artifacts/\\d+)?|api/\\d+\\.html)$`).test(u)) || (e.q && !/격리\(실행 안 함\)/.test(x))) wrong.push(n);
    await go(w, `#p-${n}--trend`); const c = $("#ch-api"); if (c.querySelector("path.l2")?.getAttribute("d").includes("L") || !/서로 다른 테스트라/.test(c.textContent) || ![...c.querySelectorAll("a.pt")].length) wrong.push(n + " 추이"); }
  t("서비스 8개의 API 테스트 숫자가 실제 실행으로 간다", S.length === 8 && sum === 56 && !wrong.length, `${S.length}개, 테스트 ${sum}개 ${wrong.join(", ")}`);
  t("첫 페이지에서도 API 통과로 센다", ev("PJ.filter(p=>p.n.startsWith('tainted-spring-')&&state(p).ks.api==='ok').length") === 8); }

/* Sonar가 돈 과제는 모두 표시된다: 값이 없으면 PR의 New code 게이트, 그것도 없으면 분석만 돎 */
{ const L = ev("PJ.filter(p=>p.sr.some(r=>r[1])||p.sn.length||p.sonar).map(p=>[p.n,state(p).ks.sonar,!!p.sonar,p.sn.length])"), only = L.filter(x => x[1] === "ran").map(x => x[0]);
  t("Sonar가 돈 과제에 빈 표시가 없다", L.every(x => ["ok", "bad", "ran"].includes(x[1])), `${L.length}개, 분석만 돎 ${only.join(", ")}`);
  await go(w, "#p-tainted-spring-community"); const x = $("#sonar"), u = [...x.querySelectorAll("a.num")].map(a => a.getAttribute("href"));
  t("값이 없는 과제는 New code를 PR 검사로 보여 주고 Overall은 없다고 적는다", /New code ?Gate ?통과 ?Bug ?0/.test(x.textContent.replace(/\s+/g, " ")) && /값은 SonarQube 서버에만/.test(x.textContent) && u.length === 5 && u.every(h => /\/tainted-spring-community\/runs\/\d+$/.test(h)), `${u.length}`);
  await go(w, "#p-spring-chaos-harness--trend"); t("실패한 PR 게이트도 나온다", $$('[data-plot="sn"] a.pt').length === ev('byName["spring-chaos-harness"].sn.length') && $$('[data-plot="sn"] a.pt').some(e => /실패, 새 이슈 13건/.test(e.dataset.tip))); }

/* 숫자와 점의 링크가 어디로 가는지: 실행, 작업, 검사, 게시 리포트, Sonar만 된다. 문서와 배지 파일은 출처 표시(.srcdoc)로만 나온다. */
const G = "https://github\\.com/baekchangjoon/[\\w.-]+/", RP = "https://reports\\.dev-temp-mail\\.com/(_test/[\\w-]+/)?suts/[\\w-]+/runs/[\\w-]+/";
const KIND = [["작업", G + "actions/runs/\\d+/job/\\d+$"], ["실행", G + "actions/runs/\\d+$"], ["Allure 리포트", "(" + G + "actions/runs/\\d+/artifacts/\\d+|https://baekchangjoon\\.github\\.io/tainted-spring-blackbox-tests/[\\w.-]+/(unit|api|e2e)/\\d+\\.html)$"], ["테스트 검사", G + "runs/\\d+$"], ["실행 목록", G + "actions$"],
  ["게시 리포트", RP + "(index|coverage/coverage|cucumber/[\\w-]+/index|hotspot/hotspots|tia/tia)\\.html$"], ["Sonar", "https://sonar\\.dev-temp-mail\\.com/dashboard\\?id=[\\w-]+$"], ["문서", "\\.(md|svg|txt)(#|$)"], ["소스", "/blob/"]].map(([k, r]) => [k, new RegExp(r)]);
const kindOf = u => KIND.find(([, r]) => r.test(u))?.[0] || "모름", OKK = new Set(["작업", "실행", "Allure 리포트", "테스트 검사", "실행 목록", "게시 리포트", "Sonar"]);
{ const tab = {}, wrong = [], lone = [];
  for (const h of ["#home", "#t-all", ...ev("PJ.flatMap(p=>['','--trend','--quality'].map(s=>'#p-'+p.n+s))")]) { await go(w, h); const nm = h.startsWith("#p-") ? (h.match(/--(\w+)$/)?.[1] || "glance") : "list", c = tab[nm] ??= {};
    $$("#page a.num, #page a.pt").forEach(a => { const u = a.getAttribute("href"); if (u.startsWith("#")) return; const k = kindOf(u); c[k] = (c[k] || 0) + 1; if (!OKK.has(k) || (k === "실행 목록" && !a.closest(".row"))) wrong.push(`${h} ${a.textContent.trim()} ${u}`); });
    $$("#tab .norep").forEach(e => { if (!e.closest("section").querySelector(".norepbox .srcdoc")) lone.push(h); }); }
  t("숫자와 점은 실행이나 리포트로만 간다", !wrong.length, wrong.slice(0, 3).join(" / ")); t("리포트 없는 숫자에는 출처가 있다", !lone.length, [...new Set(lone)].slice(0, 3).join(" ")); console.log("  링크 종류:", JSON.stringify(tab));
  t("문서에만 있는 결과는 상태에 세지 않는다", ev("PJ.every(p=>['unit','api','e2e'].every(k=>{const s=state(p).ks[k];return !(s==='ok'||s==='bad')||inP(p.res[k]).some(e=>e.u&&e.s!==null)}))"));
  t("데이터의 결과 링크도 실행이나 리포트뿐이다", ev("PJ.flatMap(p=>[...Object.values(p.res).flat().flatMap(e=>[e.u,e.cu,e.bu]),p.sonar?.u,p.hot?.u,p.tia?.u,...p.sr.map(r=>r[2]),...p.sn.map(e=>e.u)]).filter(Boolean)").every(u => OKK.has(kindOf(u)))); }

/* 추이 */
await go(w, "#p-hotspot-analysis--trend"); t("추이 순서", $$("#tab .ch>header h2").map(h => h.textContent).join("|") === "CI pass rate|Unit test|API test|E2E test|Sonar");
const pts = $$("#ch-ci a.pt"), rn = ev('byName["hotspot-analysis"].runs.filter(r=>r[2]<2)'); t("CI 점이 실행 수와 같고 그 실행으로 간다", pts.length === rn.length && pts.every((a, i) => a.getAttribute("href").endsWith("/runs/" + rn[i][3])), `${pts.length}`);
pts[3].dispatchEvent(Object.assign(new w.MouseEvent("pointermove", {bubbles: true, clientX: 50, clientY: 50}), {pointerType: "mouse"})); t("점에 올리면 정보가 나온다", $("#tip").style.opacity === "1" && /통과|실패/.test($("#tip").textContent), $("#tip").textContent);
{ const l = $$("#tab .pt"), no = l.filter(a => !a.getAttribute("href")); t("링크 없는 점은 리포트가 없다고 적는다", no.length === 24 && no.every(a => /실행 리포트 없음/.test(a.dataset.tip)), `${l.length}개 중 ${no.length}개`); }

/* API 탭과 팩터 화면 */
await go(w, "#p-spring-petclinic--api"); t("API 보는 방식 셋", $$("[data-apiv]").map(b => b.textContent).join("|") === "주소 나무|넓이 지도|노선도");
for (const v of ["tree", "area", "line"]) { await click($(`[data-apiv=${v}]`)); const l = $$("#apibox svg [data-a]").length; await click($('#apibox svg [data-a="12"]')); t(`${v}: API 17개, 누르면 팩터 화면`, l === 17 && w.location.hash === "#f-spring-petclinic-12", `${l}`); await back(); }
await go(w, "#f-spring-petclinic-12"); t("조합 보기와 직접 조합 탭", $$(".fv .tabs a").map(a => a.textContent).join("|") === "조합 보기|직접 조합");
for (const v of ["gate", "petal", "line"]) { await click($(`[data-do="view:${v}"]`)); t(`${v} 화면`, w.location.hash.endsWith(v) && $$("#fbox svg [data-v]").length > 10); }
await click($('[data-do="go:1"]')); const nm = $("#cap b").textContent; await click($('[data-do^="tmix"]')); t("넣어 보기", w.location.hash.endsWith("-mix") && $("#fbox").textContent.includes("같은 테스트가 있어요") && $("#fbox").textContent.includes(nm), nm);
await click($("#fbox [data-t]")); t("테스트 창에 코드 링크", /github\.com/.test($("#sheet a").href)); await click($('#sheet [data-do^="tline"]')); t("노선도로 돌아가기", w.location.hash.endsWith("-line") && $("#cap b").textContent === nm);
{ const v = $$("#fbox svg [data-v]").find(e => /테스트 [1-9]/.test(e.getAttribute("aria-label"))); await click(v); t("값 창의 테스트마다 코드 링크", $$("#sheet dd li").length > 0 && $$("#sheet dd li").every(l => l.querySelector("a"))); }
await click($$(".fv .tabs a")[1]); await back(); t("탭에서 뒤로 가기", w.location.hash.endsWith("-line"));
let fok = 0, fall = 0; for (const [p, l] of Object.entries(ev("Object.fromEntries(Object.entries(FACT).map(([k,v])=>[k,v.map(e=>apiIndex(byName[k],e))]))"))) for (const i of l) { fall++; await go(w, `#f-${p}-${i}`); if ($("#fbox svg") && $$("#flist details").length) fok++; } t("팩터가 있는 API는 모두 열린다", fok === fall && fall === 19, `${fok}/${fall}`);
await go(w, "#f-tainted-spring-diary-0"); t("팩터가 없는 API는 없다고 적는다", /아직 팩터를 뽑지 않은/.test($("#page").textContent)); await click($("#fex")); t("예시는 예시라고 적는다", /예시/.test($("#page").textContent) && !!$("#fbox svg"));

/* API 탭의 팩터 조합: 숫자와 주소를 FSETS와 FACT에서 따로 세어 맞춘다 */
{ const F = ev("FSETS"), X = ev("FACT"), wrong = [], ok = (n, v) => { if (!v) wrong.push(n); }, used = E => E.factors.filter(f => !f.unk).flatMap(f => f.dom), T = s => (s || $("#page")).textContent.replace(/\s+/g, " "); let tiles = 0;
  await go(w, "#p-spring-petclinic--api"); t("API 탭에 팩터 조합이 보인다", $$(".apinav a").map(a => T(a)).join("|") === "테스트 커버리지|팩터 조합 API 17개" && !!$("#apibox svg"));
  await click($$(".apinav a")[1]); t("한 번 누르면 API마다 그림이 나온다", w.location.hash === "#p-spring-petclinic--api-factor" && $$(".fcard svg").length === 16 && $$(".fv .seg a").map(a => T(a)).join("|") === "사람이 쓴 테스트 35개|자동 생성 테스트 88개|노선도|관문|꽃잎");
  await click($$(".fcard")[11]); t("그림을 누르면 노선도, 다음 탭은 직접 조합", w.location.hash === "#f-spring-petclinic-12-line" && $$(".fv .tabs a").map(a => a.textContent).join("|") === "조합 보기|직접 조합" && $("h1").textContent === "예약 만들기", w.location.hash); await back(); t("뒤로 가면 목록", w.location.hash === "#p-spring-petclinic--api-factor");
  for (const [p, sets] of Object.entries(F)) for (const [k, s] of sets.entries()) { const L = s.list || X[p], g = k ? "-" + s.k : "", api = ev(`byName["${p}"].api.apis`);
    for (const v of ["", "-gate", "-petal"]) { await go(w, `#p-${p}--api-factor${g}${v}`); const C = $$(".fcard"); tiles += C.length; ok(`${p}${g}${v} 개수`, C.length === L.length && C.every(c => c.querySelector("svg").children.length > 0));
      C.forEach(c => { const m = /^#f-(.+?)-(\d+)(-gen)?-(line|gate|petal)$/.exec(c.getAttribute("href")), a = api[m[2]], E = L.find(e => e.id === `${a.m} ${a.p}`), l = used(E); ok(`${E.id} 숫자`, T(c).endsWith(`테스트 ${E.tests.length}개 · 값 ${l.filter(x => x.t.length).length}/${l.length}`) && (m[3] || "") === g && "-" + m[4] === (v || "-line")); }); }
    ok(`${p}${g} 출처`, $(`.fsrc a[href="https://github.com/${s.repo}/commit/${s.sha}"]`) && T($(".fsrc")).includes(`${s.n}개에서 뽑았어요`) && /코드만 읽고/.test(T($(".fsrc"))) === !!s.read && !!$(".fsrc a.num") === !!s.run);
    for (const E of L) for (const v of ["line", "gate", "petal", "mix"]) { const i = api.findIndex(a => `${a.m} ${a.p}` === E.id); await go(w, `#f-${p}-${i}${g}-${v}`); const l = used(E), miss = l.filter(x => !x.t.length).length;
      ok(`${E.id} ${v}`, $("#fbox svg") && T($("#fbox .sum")).startsWith(`가능한 값 ${l.length}개, 테스트 있음 ${l.length - miss}개, 빠짐 ${miss}개예요.`) && $$("#flist > details").length === E.factors.length && $$("#fbox .mix select").length === (v === "mix" ? E.factors.length : 0) && (sets.length < 2 || $$(".fsrc .seg [aria-current]").length === 1) && $(".fv .tabs a").getAttribute("href").startsWith(`#f-${p}-${i}${g}-`)); } }
  t("묶음마다 목록과 화면의 숫자가 데이터와 맞는다", !wrong.length, `그림 ${tiles}개 ${wrong.slice(0, 3).join(" / ")}`);
  await go(w, "#f-spring-petclinic-12-gate"); await click($$(".fsrc .seg a")[1]); t("API 화면에서 테스트를 바꿔도 보던 그림이 남는다", w.location.hash === "#f-spring-petclinic-12-gen-gate" && /테스트 48개/.test(T($("#fbox")))); await click($('[data-do="view:petal"]')); t("바꾼 테스트가 이어진다", w.location.hash === "#f-spring-petclinic-12-gen-petal"); await back(); await back(); t("뒤로 가면 앞의 테스트", w.location.hash === "#f-spring-petclinic-12-gate");
  await go(w, "#f-spring-petclinic-9"); t("한쪽 테스트에만 있는 API", T($(".fsrc")).includes("사람이 쓴 테스트 없음") && !!$("#fbox svg"));
  await go(w, "#f-spring-petclinic-12-line"); await click($$("#fbox svg [data-v]").find(e => /빠진 값/.test(e.getAttribute("aria-label")))); t("빠진 값 창에 기대와 코드 링크", /빠짐/.test(T($("#sheet"))) && /기대하는 응답/.test(T($("#sheet"))) && /blob\/b6f9393\w+\/src\/main\/.+#L\d+/.test($("#sheet dd a").href)); await click($("#sheet [data-close]"));
  const none = ev("PJ.filter(p=>p.api&&!FSETS[p.n]).map(p=>p.n)"), no = []; for (const n of none) { await go(w, `#p-${n}--api-factor`); if (!/아직 팩터를 뽑지 않은 과제예요/.test(T()) || $(".fcard")) no.push(n); } t("뽑지 않은 과제는 없다고만 적는다", none.length > 0 && !no.length, `${none.length}개`);
  await go(w, "#p-token-stats--api-factor"); t("API가 없는 과제의 팩터 주소는 첫 페이지로", $("h1").textContent === "품질 현황"); await go(w, "#p-spring-petclinic--api-factor"); ev('Period.set("range","2026-12-01","2026-12-10");Nav.paint(true)'); t("팩터도 기간 밖이면 없다고 적는다", !$(".fcard") && !!$(".fv [data-per=all]")); await click($(".fv [data-per=all]")); t("전체로 돌아오면 다시 나온다", $$(".fcard").length === 16); }

/* 커버리지맵: 숫자는 COVER에서 따로 세어 화면과 맞춘다 */
{ const T = () => $("#tab").textContent.replace(/\s+/g, " "), C = ev("COVER.projects"), N = Object.keys(C), sat = l => l.filter(r => r.v[0] === "S").length, fr = l => l.length ? `${sat(l)}/${l.length}` : "", h2 = () => $("#cmap h2").textContent;
  await go(w, "#p-spring-petclinic"); t("과제 상세 탭 순서", $$(".tabs.five a").map(a => a.textContent).join("|") === "한눈에|추이|API|코드 품질|커버리지맵");
  await click($$(".tabs.five a")[4]); t("커버리지맵 탭으로 간다", w.location.hash === "#p-spring-petclinic--map"); t("그림 순서", $$("#tab .seg a").map(a => a.textContent).join("|") === "도메인 그래프|파급 물결|우선순위|직접 채우기");
  const none = []; for (const n of ev("PJ.map(p=>p.n)").filter(n => !N.includes(n))) { await go(w, `#p-${n}--map`); if (!/업무 규칙 결과가 없어요/.test(T()) || $("#cmap") || /\d/.test(T())) none.push(n); } t("데이터가 없는 과제는 없다고만 적는다", N.length === 2 && !none.length, none.join(", "));
  for (const n of N) { const D = C[n], R = D.rules, A = Object.fromEntries(D.areas.map(a => [a.n, R.filter(r => r.a === a.n)])), touch = a => R.filter(r => r.a === a || r.u.includes(a)), both = (a, b) => R.filter(r => r.a === a && r.u.includes(b) || r.a === b && r.u.includes(a)), G = `#p-${n}--map`, wrong = [];
    const seen = (k = "dom") => Object.fromEntries($$(`#cmap svg [data-cm^="${k}:"]`).map(e => [e.dataset.cm.split(":")[1], [...e.querySelectorAll("text")].map(x => x.textContent).find(x => /^\d+\/\d+$/.test(x)) || ""])), ok = (name, v, more = "") => { if (!v) wrong.push(`${name} ${more}`); };
    const graph = (add = "") => D.areas.every(a => seen()[a.n] === (a.n === add ? `${A[a.n].length}/${A[a.n].length}` : fr(A[a.n])));
    await go(w, G); ok("제목", h2().startsWith(sat(R) ? `업무 규칙 ${R.length}개 중 ${sat(R)}개` : `업무 규칙 ${R.length}개를 지키는 테스트가 없어요`), h2()); ok("도메인 숫자", graph(), JSON.stringify(seen())); D.rel.forEach(([a, b], i) => ok("관계 숫자", ($(`#cmap [data-cm="link:${i}"] text`)?.textContent || "") === fr(both(a, b)), a + b));
    ok("출처와 커밋", $("#cmap .src a").getAttribute("href") === `https://github.com/${D.repo}/commit/${D.sha}` && /12월 29일/.test($("#cmap .src").textContent)); if (n === "spring-petclinic") ok("추정과 빠진 규칙", /지키는 8개 중 5개는 추정/.test(T()) && /화면 입력을 거절하는 코드 9곳은/.test(T())); else ok("모듈 하나", /order-service 모듈만/.test(T()));
    await go(w, G + "-ripple"); for (const a of D.areas.filter(a => touch(a.n).length)) { const l = touch(a.n); w.eval(`document.querySelector('#cmap [data-cm="rip:${a.n}"]')`) && await click($(`#cmap [data-cm="rip:${a.n}"]`)); ok("파급 제목", h2().includes(`규칙 ${l.length}개`) && (sat(l) ? h2().includes(`${l.length - sat(l)}개는 아직`) || sat(l) === l.length : /모두 아직 못/.test(h2())), a.n + h2()); ok("파급 순위", D.areas.filter(b => touch(b.n).length).every(b => $$(`#cmap [data-cm="rip:${b.n}"]`).some(e => e.textContent.includes(fr(touch(b.n))))), a.n); }
    await go(w, G + "-rank"); D.areas.forEach(a => { const x = $$(`#cmap [data-cm="dom:${a.n}"] text`).map(e => e.textContent).find(s => /^\d+$/.test(s)); ok("우선순위 숫자", A[a.n].length ? +x === A[a.n].length - sat(A[a.n]) : x === undefined, a.n); });
    await go(w, G); await click($("#cmap .cn")); ok("숫자를 누르면 규칙이 열린다", !$("#sheet").hidden && $$("#sheet [data-r]").length > 0); await click($("#sheet [data-r]")); ok("규칙 창의 코드 링크", $("#sheet dd a").getAttribute("href").startsWith(`https://github.com/${D.repo}/blob/${D.sha}/`)); await click($("#sheet [data-close]"));
    for (const a of D.areas) { await go(w, G); await click($(`#cmap [data-cm="dom:${a.n}"]`)); ok("도메인 화면", w.location.hash === `${G}-d-${a.n}` && $$("#cmap .cstage [data-r]").length === A[a.n].length && $("#cmap h2").textContent.includes(a.ko), a.n); }
    await back(); ok("도메인에서 뒤로", w.location.hash === G);
    await go(w, G + "-fill"); const gap = R.length - sat(R), top = [...D.areas].sort((a, b) => (A[b.n].length - sat(A[b.n])) - (A[a.n].length - sat(A[a.n])))[0].n, big = () => $("#cmap .cbig span").textContent; ok("채울 규칙 수", $$("#cmap .clots [data-r]").length === gap); await click($('[data-cm="by:area"]')); ok("도메인으로 묶기", $$("#cmap .clots [data-r]").length === gap);
    await click($(`[data-cm="lot:${top}"]`)); const now = sat(R) + A[top].length - sat(A[top]); ok("도메인 하나 채우기", big() === `${now} / ${R.length}` && $("#cmap .cbig b").textContent === `${Math.round(100 * now / R.length)}%`, big());
    await go(w, G); ok("채운 것이 그래프에 남는다", graph(top) && /더해 본 그림/.test(T())); await go(w, G + "-rank"); ok("채운 것이 우선순위에 남는다", !$$(`#cmap [data-cm="dom:${top}"] text`).some(e => /^[1-9]\d*$/.test(e.textContent))); await click($('[data-cm="clear:1"]')); await go(w, G); ok("되돌리기", graph() && !/더해 본 그림/.test(T()));
    t(`커버리지맵 ${n}`, !wrong.length, `규칙 ${R.length}개, 지킴 ${sat(R)} ${wrong.slice(0, 3).join(" / ")}`); }
  await go(w, "#p-spring-petclinic--map-r5"); t("규칙 주소로 바로 연다", !$("#sheet").hidden && $("#sheet h2").textContent === C["spring-petclinic"].rules[5].ko); await go(w, "#p-spring-petclinic--trend-x"); t("다른 탭에 없는 주소는 첫 페이지로", $("h1").textContent === "품질 현황");
  await go(w, "#p-spring-petclinic--map"); ev('Period.set("range","2026-12-01","2026-12-10");Nav.paint(true)'); t("기간 밖이면 없다고 적고 전체로 가는 단추", /이 기간에 업무 규칙 결과가 없어요/.test(T()) && !!$("#tab [data-per=all]")); await click($("#tab [data-per=all]")); t("전체로 돌아오면 다시 나온다", !!$("#cmap svg")); }

/* 기간 */
await go(w, "#home"); for (const h of ["#home", "#t-all", "#p-bbtg", "#p-bbtg--trend", "#p-bbtg--api", "#p-bbtg--quality", "#f-bbtg-0"]) { await go(w, h); t(`${h}에 기간과 검색이 있다`, $$("#per [data-per]").length === 4 && !!$("#q") && !!$("#top").contains($("#q"))); }
await go(w, "#home"); const cnt = () => $$(".totals b").map(b => +b.textContent); const c0 = cnt(); await click($('[data-per="7d"]')); const c7 = cnt(), old = ev("PJ.filter(p=>![...p.runs.map(r=>r[0]),...['unit','api','e2e'].flatMap(k=>p.res[k].map(e=>e.t)),p.sonar?p.sonar.t:0].some(t=>t>=TD.asof-7*86400)).length");
t("최근 1주일", c7[2] + c7[3] === old && c7.reduce((a, b) => a + b) === 34, `${c0} → ${c7}`); await click($('[data-per="1d"]')); t("최근 1일은 1주일보다 적거나 같다", cnt()[0] + cnt()[1] <= c7[0] + c7[1], `${cnt()}`);
await go(w, "#p-hotspot-analysis--trend"); t("기간이 다른 페이지에도 이어진다", $$("#ch-ci .pt").length === ev('byName["hotspot-analysis"].runs.filter(r=>r[2]<2&&r[0]>=TD.asof-86400).length'), `${$$("#ch-ci .pt").length}`);
await click($('[data-per="range"]')); t("날짜 지정 창", !$("#days").hidden); $("#d1").value = "2026-11-20"; $("#d2").value = "2026-11-20"; await click($("#apply")); { const a = Date.parse("2026-11-20T00:00+09:00") / 1000; t("날짜 지정", $$("#ch-ci .pt").length === ev(`byName["hotspot-analysis"].runs.filter(r=>r[2]<2&&r[0]>=${a}&&r[0]<${a + 86400}).length`) && /11월 20일부터/.test($("#when").textContent), `${$$("#ch-ci .pt").length}`); }
await go(w, "#p-token-stats"); t("기간에 없으면 없다고 적고 전체로 가는 단추", !!$("#tab [data-per=all]")); await click($("#tab [data-per=all]")); t("전체로 돌아온다", ev("Period.k") === "all");

/* 검색 */
await go(w, "#home"); const type = async s => { $("#q").value = s; $("#q").dispatchEvent(new w.Event("input", {bubbles: true})); await tick(w); };
await type("petclinic"); t("검색: 과제", !!$('#hits a[href="#p-spring-petclinic"]') && $$(".cell:not(.dim)").length === 1); await type("/api/reservations"); t("검색: API", !!$('#hits a[href^="#f-spring-petclinic-"]')); await type("roomNumber"); t("검색: 팩터", /팩터/.test($("#hits").textContent)); t("검색: 팩터는 뽑은 테스트마다", /사람이 쓴 테스트/.test($("#hits").textContent) && !!$('#hits a[href="#f-spring-petclinic-12-gen"]')); await type("fullCrud"); t("검색: 테스트는 코드로", /github\.com/.test($("#hits a").href)); await type("보호자"); t("검색: 도메인과 규칙은 커버리지맵으로", !!$('#hits a[href="#p-spring-petclinic--map-d-Owner"]') && !!$('#hits a[href^="#p-spring-petclinic--map-r"]')); await type("없는말zzz"); t("검색: 없음", /없어요/.test($("#hits").textContent));
await type("bbtg"); $("#q").dispatchEvent(new w.KeyboardEvent("keydown", {key: "Enter", bubbles: true})); await tick(w); t("엔터로 첫 결과", /^#p-/.test(w.location.hash), w.location.hash); await type("");

/* 예시 값 */
await go(w, "#p-token-stats"); t("처음에는 지어낸 값이 없다", !$$("#tab .ex").length); const s0 = ev("JSON.stringify(PJ.map(p=>state(p).txt))"); $("#fill").checked = true; $("#fill").onchange(); await tick(w); t("켜면 빗금과 예시 표시", $$("#tab .ex").length > 5 && $$("#tab .fake").length > 2); t("예시 값에는 링크가 없다", !$$("#tab .ex a, #tab a .ex").length); await go(w, "#home"); t("예시가 첫 페이지 상태를 바꾸지 않는다", s0 === ev("JSON.stringify(PJ.map(p=>state(p).txt))")); ev("Sample.on=false");

/* 링크: 안쪽은 모두 열리고, 바깥은 허용한 주소뿐 */
const inn = new Set(), out = new Set(); const all = ["#home", "#t-all", ...ev("TD.tags.map(t=>'#t-'+t[0])"), ...ev("PJ.flatMap(p=>['','--trend','--api','--quality','--map'].map(s=>'#p-'+p.n+s))"), ...ev("CoverMap.names().flatMap(n=>['-ripple','-rank','-fill','-r0',...CoverMap.get(n).areas.map(a=>'-d-'+a.n)].map(s=>'#p-'+n+'--map'+s))"), ...ev("PJ.flatMap(p=>(p.api?.apis||[]).map((a,i)=>'#f-'+p.n+'-'+i))"), ...ev("PJ.filter(p=>p.api).map(p=>'#p-'+p.n+'--api-factor')"), ...["", "-gate", "-petal"].map(v => "#p-spring-petclinic--api-factor-gen" + v)];
for (const h of all) { await go(w, h); $$("#page a[href]").forEach(a => { const x = a.getAttribute("href"); (x.startsWith("#") ? inn : out).add(x); }); $$("#page a[href^=http]").forEach(a => { if (a.getAttribute("target") !== "_blank") t("새 창으로 열기", false, a.outerHTML.slice(0, 80)); }); }
ev("PJ.flatMap(p=>p.api?.tests||[]).concat(Object.values(FACT).flat().flatMap(e=>e.tests),Object.values(FSETS).flat().flatMap(s=>s.list||[]).flatMap(e=>[e,...e.tests,...e.factors.flatMap(f=>f.dom),...e.tests.flatMap(t=>Object.values(t.ev).map(x=>({u:x[0]})))]))").forEach(x => x.u && out.add(x.u));
let ib = []; for (const h of inn) { await go(w, h); if (h !== "#home" && $("h1").textContent === "품질 현황") ib.push(h); } t("안쪽 링크가 모두 열린다", !ib.length, `${inn.size}개 ${ib.slice(0, 3)}`);
const host = [...new Set([...out].map(u => new URL(u).host))]; t("바깥 링크 주소", host.every(h => ["github.com", "baekchangjoon.github.io", "reports.dev-temp-mail.com", "sonar.dev-temp-mail.com"].includes(h)), host.join(", ")); (await import("fs")).writeFileSync("/tmp/links.txt", [...out].join("\n"));
t("화면 오류 없음", !errs.length, errs.slice(0, 2).join(" "));
console.log(`${n - bad}/${n} 통과`); process.exit(bad ? 1 : 0);
