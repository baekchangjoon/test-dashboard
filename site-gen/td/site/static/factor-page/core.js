// 팩터 조합 페이지의 공통 부분: 데이터 도우미, 그림 도우미, 화면 이동, 상세 창.
// 값을 나타내는 표시는 data-v="엔드포인트|팩터|값", 테스트를 나타내는 표시는 data-t="엔드포인트|번호"를 가진다.
const {head: HEAD, endpoints: FD} = JSON.parse(document.getElementById("factor-data").textContent);
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const WORTH = ["결함 의심", "보강 추천", "규칙 확인 필요", "확인 못 함"]; // 먼저 볼 후보. 나머지 판정과 후보로 고르지 않은 값은 미뤄도 된다
FD.forEach((E, e) => { E.i = e; E.f = {}; E.factors.forEach(f => { E.f[f.id] = f; f.v = {}; f.dom.forEach(v => { f.v[v.id] = v; v.f = f; v.E = E; v.key = `${e}|${f.id}|${v.id}`; }); }); });
// u = 테스트가 씀, w = 빠졌고 추가할 만함, m = 빠졌지만 미뤄도 됨, x = 범위를 모르는 팩터의 값이라 빠졌다고 할 수 없음
const st = v => v.t.length ? "u" : v.f.unk ? "x" : WORTH.includes(v.c) ? "w" : "m";
const known = E => E.factors.filter(f => !f.unk);
const vals = E => known(E).flatMap(f => f.dom);
const cnt = l => ({n: l.length, u: l.filter(v => st(v) === "u").length, miss: l.filter(v => st(v) !== "u").length, w: l.filter(v => st(v) === "w").length});
const byKey = k => { const [e, f, v] = k.split("|"); return FD[e].f[f].v[v]; };
const byT = k => { const [e, i] = k.split("|"); return [FD[e], FD[e].tests[i], +i]; };
const gapName = v => v.f.unk ? "범위 모름" : v.c === undefined ? "넣었지만 앞에서 끝나 닿지 않음" : "빠짐" + (v.c ? " · " + v.c : "");
// 글자 너비 어림: 그리기 전에 줄이거나 자리를 잡을 때 쓴다
const tw = (s, z = 15) => [...String(s)].reduce((a, c) => a + (c.charCodeAt(0) > 0x2e80 ? .92 : /[ .,'·()\-:;|il]/.test(c) ? .31 : /[A-Z0-9_→]/.test(c) ? .64 : .56), 0) * z;
const fit = (s, w, z = 15) => { s = String(s); if (tw(s, z) <= w) return s; while (s && tw(s + "…", z) > w) s = s.slice(0, -1); return s.trimEnd() + "…"; };
const n1 = x => Math.round(x * 10) / 10;
const T = (x, y, s, c = "") => `<text x="${n1(x)}" y="${n1(y)}" class="${c}">${esc(s)}</text>`;
const A = (url, s) => url ? `<a class="go" href="${esc(url)}" target="_blank" rel="noopener">${esc(s)}</a>` : esc(s);
const file = at => at.replace(/^.*\//, "");
const dv = v => `data-v="${esc(v.key)}" tabindex="0" role="button" aria-label="${esc(`${v.f.label}, ${v.label}, ${v.t.length ? `테스트 ${v.t.length}개` : gapName(v)}`)}"`;
const doo = (a, l) => `data-do="${esc(a)}" tabindex="0" role="button" aria-label="${esc(l)}"`;
const svg = (w, h, s, l) => `<svg width="${n1(w)}" height="${n1(h)}" viewBox="0 0 ${n1(w)} ${n1(h)}" role="group" aria-label="${esc(l)}">${s}</svg>`;
const mark = (v, x, y, r, i = 0) => `<circle cx="${n1(x)}" cy="${n1(y)}" r="${r}" class="f${st(v)} a" style="--i:${i}" ${dv(v)}/>`;
const changed = (E, t) => t.m.map(id => E.f[id].v[t.v[id]]);
const seg = (name, opts, cur) => `<span class="seg" role="group">${opts.map(([k, l]) => `<button data-do="${name}:${k}" aria-pressed="${k == cur}">${esc(l)}</button>`).join("")}</span>`;
const KEY = `<p class="key"><span><i class="u"></i>테스트가 쓴 값</span><span><i class="w"></i>빠짐, 추가할 만함</span><span><i class="m"></i>빠짐, 미뤄도 됨</span></p>`;

const App = {
  ep: 0, views: {}, cur: null, w: 0, timer: 0, toTop: false,
  MAIN: ["line", "gate", "petal"], main: "line", // 첫 탭에서 바꿔 보는 세 가지. 둘째 탭은 늘 직접 조합(mix)이다
  add(v) { this.views[v.id] = v; },
  stop() { clearInterval(this.timer); this.timer = 0; },
  start() {
    this.box = $("#app");
    this.box.innerHTML = `<div class="top">${HEAD.back ? `<a class="back" href="${esc(HEAD.back)}">‹ 뒤로</a>` : ""}<span>팩터 시각화. ${A(HEAD.repo, HEAD.system)} 테스트에서 읽은 값입니다. 커밋 ${A(HEAD.commitUrl, HEAD.commit)}</span></div><nav aria-label="화면 바꾸기"></nav><main id="main"></main><aside id="sheet" hidden aria-live="polite"></aside><div id="tip" role="tooltip"></div>`;
    let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (this.width() !== this.w) this.paint(true); }, 120); });
    addEventListener("hashchange", () => this.open());
    const pick = e => e.target.closest?.("[data-do],[data-v],[data-t]");
    const act = e => {
      const el = pick(e); if (!el) return false;
      if (el.dataset.do) { const [a, ...b] = el.dataset.do.split(":"); this.do(a, b.join(":")); }
      else if (el.dataset.v) { this.cur.onValue?.(byKey(el.dataset.v)); this.openValue(byKey(el.dataset.v)); }
      else { const [E, , i] = byT(el.dataset.t); if (this.cur.onTest) { this.cur.onTest(E, i); this.close(); } else this.openTest(E, i); }
      return true;
    };
    document.addEventListener("click", act);
    document.addEventListener("change", e => { if (e.target.id === "api") this.do("ep", e.target.value); });
    document.addEventListener("keydown", e => {
      if (e.key === "Escape") this.close();
      if ((e.key === "Enter" || e.key === " ") && e.target.ownerSVGElement && act(e)) e.preventDefault();
    });
    document.addEventListener("pointermove", e => { if (e.pointerType === "mouse") this.tip(pick(e), e); });
    document.addEventListener("pointerdown", () => this.tip(null));
    this.ep = FD.reduce((a, E) => E.tests.length * E.factors.length > FD[a].tests.length * FD[a].factors.length ? E.i : a, 0);
    this.open();
  },
  // 주소: #/<화면>/<엔드포인트>. 모르는 이름이면 노선도와 지금 엔드포인트
  link(id, ep = this.ep) { return `#/${id}/${FD[ep].id}`; },
  go(id) { this.toTop = true; const h = this.link(id); if (location.hash === h) this.open(); else location.hash = h; },
  toMix(E, set) { this.setApi(E.i); const m = this.views.mix; m.c = {...m.base(E), ...set}; this.go("mix"); },
  toLine(E, i) { this.setApi(E.i); this.views.line.i = i; this.go("line"); },
  setApi(e) { if (e === this.ep) return; this.ep = e; Object.values(this.views).forEach(v => v.reset?.()); },
  width() { return Math.min(1180, (this.box.clientWidth || innerWidth) - 32); },
  open() {
    const [, id, ep] = location.hash.split("/"), e = FD.findIndex(E => E.id === ep);
    this.stop(); this.close(); this.tip(null); if (e >= 0) this.setApi(e);
    this.cur = this.views[id] || this.views[this.main]; if (this.cur.id !== "mix") this.main = this.cur.id;
    this.box.classList.toggle("wide", this.width() >= 860); this.paint();
    if (this.toTop) { this.toTop = false; scrollTo(0, 0); }
  },
  paint(still) {
    const v = this.cur, E = FD[this.ep], h = v.head(E), mix = v.id === "mix", on = x => x ? ' aria-current="page"' : ""; this.w = this.width();
    $("nav").innerHTML = `<a href="${esc(this.link(this.main))}"${on(!mix)}>조합 보기</a><a href="${esc(this.link("mix"))}"${on(mix)}>직접 조합</a>`;
    const kinds = mix ? "" : `<div><span class="seg" role="group" aria-label="보는 방식">${this.MAIN.map(m => `<a href="${esc(this.link(m))}"${on(m === v.id)}>${this.views[m].name}</a>`).join("")}</span></div>`;
    const few = FD.length <= 4 && FD.reduce((a, e) => a + tw(e.name, 17) + 30, 8) <= this.w;
    const api = FD.length < 2 ? "" : few ? seg("ep", FD.map((e, i) => [i, e.name]), this.ep) : `<select class="pick" id="api" aria-label="API">${FD.map((e, i) => `<option value="${i}"${i === this.ep ? " selected" : ""}>${esc(`${e.name} (테스트 ${e.tests.length}개)`)}</option>`).join("")}</select>`;
    const c = cnt(vals(E)), unk = E.factors.filter(f => f.unk).map(f => f.label);
    $("#main").innerHTML = `<header class="head">${kinds}<h1>${esc(h[0])}</h1><p class="lead">${esc(h[1])}</p><div class="tools">${api}${v.tools ? v.tools(E) : ""}</div></header>${mix ? "" : KEY}<div id="stage"${still ? ' class="still"' : ""}></div>
<div class="sum"><p>${esc(E.name)}(${A(E.url, E.title)})에서 가능한 값 ${c.n}개, 테스트 있음 ${c.u}개, 빠짐 ${c.miss}개입니다. 빠진 값 중 ${c.w}개는 추가할 만합니다.${unk.length ? ` 가능한 값의 범위를 알 수 없는 ${esc(unk.join(", "))}는 개수에서 뺐습니다.` : ""}</p>
${E.off.length ? `<p>이 화면에 그리지 못한 후보: ${esc(E.off.map(o => `${o.title} (${o.verdict})`).join(", "))}</p>` : ""}<p>팩터, 값, 판정은 AI가 코드를 읽고 정했습니다. ${HEAD.probe.ran ? "추가할 만한 값은 직접 요청을 보내 본 결과입니다." : "요청은 보내 보지 않았습니다."}</p></div>`;
    v.draw($("#stage"), E, this.w, this.w < 620);
  },
  do(a, b) {
    if (a === "ep") { this.setApi(+b); history.replaceState(null, "", this.link(this.cur.id)); this.stop(); this.close(); this.paint(); return; }
    if (a === "vmix") { const v = byKey(b); return this.toMix(v.E, {[v.f.id]: v.id}); }
    if (a === "tmix") { const [E, t] = byT(b); return this.toMix(E, t.v); }
    if (a === "tline") { const [E, , i] = byT(b); return this.toLine(E, i); }
    if (a === "close") return this.close();
    this.cur.on?.(a, b, FD[this.ep]);
  },
  tip(el, e) {
    const t = $("#tip"); let s = "";
    if (el?.dataset.v) { const v = byKey(el.dataset.v); s = `${esc(v.label)}<small>${esc(v.f.label)} · ${v.t.length ? `테스트 ${v.t.length}개` : esc(gapName(v))}</small>`; }
    t.style.opacity = s ? 1 : 0; if (!s) return;
    t.innerHTML = s; const w = t.offsetWidth, h = t.offsetHeight, b = this.box.getBoundingClientRect();
    t.style.left = Math.max(4, Math.min(b.width - w - 4, e.clientX - b.left + 14)) + "px"; t.style.top = (e.clientY + h + 24 > innerHeight ? e.clientY - h - 12 : e.clientY + 18) - b.top + "px";
  },
  close() { $("#sheet").hidden = true; },
  sheet(s) { const b = $("#sheet"); b.innerHTML = `<button class="x" data-do="close" aria-label="닫기">✕</button>` + s; b.hidden = false; b.scrollTop = 0; },
  carry(a, label) { return `<div class="tools" style="margin-top:12px"><button class="btn main" data-do="${esc(a)}">${label}</button></div>`; },
  openValue(v) {
    const s = st(v), row = (a, b) => b ? `<div><dt>${a}</dt><dd>${b}</dd></div>` : "";
    this.sheet(`<p style="color:var(--mute)">${esc(v.E.name)} · ${esc(v.f.label)}</p><h2>${esc(v.label)}</h2><span class="tag ${s}">${s === "u" ? `테스트 ${v.t.length}개` : esc(gapName(v))}</span>${this.cur.id === "mix" ? "" : this.carry("vmix:" + v.key, "직접 조합에 넣어 보기")}<dl>` +
      (s === "u" ? row("이 값의 처리", esc(v.exp)) : row("요청", esc(v.req)) + row("기대", esc(v.exp)) + row("보내 보고 받은 결과", esc(v.got)) + row("코드로 읽은 예상", esc(v.guess)) + row("왜 빈칸인가", esc(v.why))) +
      row("근거 코드", A(v.url, file(v.at))) +
      (s === "u" ? row("이 값을 쓴 테스트", `<ul>${v.t.map(i => `<li><button data-t="${v.E.i}|${i}">${esc(v.E.tests[i].n)}</button></li>`).join("")}</ul>`) : "") + `</dl>`);
  },
  openTest(E, i) {
    const t = E.tests[i], c = changed(E, t);
    this.sheet(`<p style="color:var(--mute)">${esc(E.name)} 테스트</p><h2 style="overflow-wrap:anywhere;font-size:18px">${A(t.url, t.n)}</h2>${this.cur.id === "mix" ? this.carry(`tline:${E.i}|${i}`, "노선도에서 보기") : this.carry(`tmix:${E.i}|${i}`, "직접 조합에 넣어 보기")}<dl><div><dt>응답</dt><dd>${esc(t.out)}</dd></div>
<div><dt>기준에서 바꾼 값</dt><dd>${c.length ? `<ul>${c.map(v => `<li><button data-v="${esc(v.key)}">${esc(v.f.label)}: ${esc(v.label)}</button></li>`).join("")}</ul>` : "없음 (기준값 그대로)"}</dd></div>
<div><dt>멈춘 곳</dt><dd>${t.stop ? esc(E.f[t.stop].label) + "에서 끝남" : "끝까지 처리됨"}</dd></div>${t.doc ? `<div><dt>코드에 적힌 설명</dt><dd>${esc(t.doc)} (${A(t.url, file(t.at))})</dd></div>` : ""}</dl>`);
  }
};
