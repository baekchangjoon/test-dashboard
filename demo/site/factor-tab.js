// API 탭의 팩터 조합: 팩터를 뽑은 API를 작은 그림으로 늘어놓고, 누르면 그 API의 조합 보기로 간다. 큰 그림은 factor-views.js.
// FSETS[과제]는 팩터를 뽑은 테스트의 묶음이고 첫 묶음이 기본이다. list가 없는 묶음은 FACT를 쓴다.
const FactorTab = {
  SUB: /^factor(-gen)?(-(line|gate|petal))?$/,
  sets: p => FSETS[p.n] || [], list: (p, s) => s.list || FACT[p.n] || [],
  // 묶음이 붙은 주소. 기본 묶음이면 붙이지 않는다.
  at(p, i, s) { return `f-${p.n}-${i}${s && s !== this.sets(p)[0] ? "-" + s.k : ""}`; },
  tab(p, s, v) { return `#p-${p.n}--api-factor${s && s !== this.sets(p)[0] ? "-" + s.k : ""}${v && v !== "line" ? "-" + v : ""}`; },
  // 이 과제에서 팩터를 볼 수 있는 API의 번호
  ids(p) { return [...new Set(this.sets(p).flatMap(s => this.list(p, s).map(E => apiIndex(p, E))))].filter(i => i >= 0); },
  nav(p, sub) { const n = this.ids(p).length, on = x => x ? ' aria-current="page"' : "";
    return `<nav class="seg apinav" aria-label="API 탭에서 볼 것"><a href="#p-${p.n}--api"${on(!sub)}>테스트 커버리지</a><a href="${this.tab(p, null, FactorViews.last)}"${on(sub)}><span>팩터 조합 <small>${n ? `API ${n}개` : "없음"}</small></span></a></nav>`; },
  // 묶음을 바꾸는 단추와, 그 묶음을 어디서 어떻게 뽑았는지. to(s)는 {n: 테스트 수, u: 주소}이고 없으면 누를 수 없다.
  source(p, S, to) { const l = this.sets(p), c = `https://github.com/${S.repo}/commit/${S.sha}`;
    return `<div class="fsrc">${l.length > 1 ? `<span class="seg" role="group" aria-label="팩터를 뽑은 테스트">${l.map(s => { const x = to(s); return x ? `<a href="#${x.u}"${s === S ? ' aria-current="page"' : ""}><span>${esc(s.name)} <small>${x.n}개</small></span></a>` : `<span class="off"><span>${esc(s.name)} <small>없음</small></span></span>`; }).join("")}</span>` : ""}
<p class="src">${esc(S.repo.split("/")[1])}의 ${esc(S.what)} ${S.n}개에서 뽑았어요(<a href="${c}" target="_blank" rel="noopener">커밋 ${S.sha.slice(0, 7)}</a>, ${day(S.t)}).${S.run ? ` 그날 실행에서 ${num(`${S.run.p}/${S.run.n}`, S.run.u, daytime(S.run.t))} 통과했어요.` : ""}${S.read ? " <b>빠진 값은 코드만 읽고 적었고, 요청을 보내 확인하지는 않았어요.</b>" : ""}</p></div>`; },
  draw(p, sub) { const l = this.sets(p), m = this.SUB.exec(sub), v = m[3] || "line", S = (m[1] && l.find(s => s.k === "gen")) || l[0];
    if (!S) return `<div class="blank"><h2>아직 팩터를 뽑지 않은 과제예요</h2><p class="mut">지금은 ${Object.keys(FSETS).map(n => `<a href="#p-${n}--api-factor">${esc(n)}</a>`).join(", ")}에만 있어요.</p></div>`;
    FactorViews.last = v; const L = this.list(p, S).map(E => ({E, i: apiIndex(p, E)})).filter(x => x.i >= 0).sort((a, b) => a.i - b.i), rest = this.ids(p).filter(i => !L.some(x => x.i === i)), A = p.api.apis;
    const W = width() < 640 ? 150 : 220, H = Math.round(W * .62);
    return `<section class="panel fv">${this.source(p, S, s => ({n: s.n, u: this.tab(p, s, v).slice(1)}))}
<span class="seg" role="group" aria-label="보는 방식">${FactorViews.MAIN.map(([k, n]) => `<a href="${this.tab(p, S, k)}"${k === v ? ' aria-current="page"' : ""}>${n}</a>`).join("")}</span>
${!Period.has(S.t) ? emptyBox(true, S.t) : `<h2 style="margin-top:16px">그림을 누르면 그 API의 조합이 열려요</h2><p class="lead">파랑은 테스트가 쓴 값, 주황은 빠진 값이에요. 값 3/7은 가능한 값 7개 중 3개를 썼다는 뜻이에요. 직접 조합은 열린 화면의 다음 탭에 있어요.</p>
<div class="fgal">${L.map(({E, i}) => { const c = FactorViews.count(E); return `<a class="fcard" href="#${this.at(p, i, S)}-${v}">${FactorViews.mini(E, v, W, H)}<span><b>${esc(A[i].s)}</b><small>테스트 ${E.tests.length}개 · 값 ${c.u}/${c.n}</small></span></a>`; }).join("")}</div>
${rest.length ? `<p class="src">이 테스트들이 부르지 않는 API: ${rest.map(i => `<a href="#f-${p.n}-${i}-${v}">${esc(A[i].s)}</a>`).join(", ")}</p>` : ""}`}</section>`; },
};
