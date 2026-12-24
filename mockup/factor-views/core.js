// Shared parts of the ten pages: data helpers, svg helpers, routing, detail sheet, tooltip.
// Every mark that stands for a value carries data-v="api|factor|value"; every mark that stands for a test carries data-t="api|index".
let R = document; // the page, or the shadow root when the views live inside another screen
const $ = (s, r = R) => r.querySelector(s), $$ = (s, r = R) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const VD = {
  catch: ["결함을 잡는 값", "서버 코드를 일부러 망가뜨렸을 때 이 값을 넣은 테스트가 알아챘습니다."],
  rule: ["규칙을 묻는 값", "지금 동작이 의도한 규칙인지 확인해야 하는 값입니다."],
  blind: ["구분 안 되는 값", "다른 실패와 똑같은 500이 돌아와 무엇이 막았는지 알 수 없습니다."],
  same: ["이미 가 본 길", "기존 테스트와 같은 경로로 처리됐습니다."]};
const VO = ["catch", "rule", "blind", "same"];
FD.forEach((E, e) => { E.i = e; E.f = {}; E.factors.forEach(f => { E.f[f.id] = f; f.v = {}; f.dom.forEach(v => { f.v[v.id] = v; v.f = f; v.E = E; v.key = `${e}|${f.id}|${v.id}`; }); }); });
// u = has a test, w = missing and worth adding, m = missing but can wait
const st = v => v.t.length ? "u" : v.c === "catch" || v.c === "rule" ? "w" : "m";
const known = E => E.factors.filter(f => !f.unk);
const vals = E => known(E).flatMap(f => f.dom);
const cnt = l => ({n: l.length, u: l.filter(v => st(v) === "u").length, miss: l.filter(v => st(v) !== "u").length, w: l.filter(v => st(v) === "w").length});
const ALL = FD.flatMap(vals), TOT = cnt(ALL);
const byKey = k => { const [e, f, v] = k.split("|"); return FD[e].f[f].v[v]; };
const byT = k => { const [e, i] = k.split("|"); return [FD[e], FD[e].tests[i], +i]; };
const tw = (s, z = 15) => [...String(s)].reduce((a, c) => a + (c.charCodeAt(0) > 0x2e80 ? .92 : /[ .,'·()\-:;|il]/.test(c) ? .31 : /[A-Z0-9_→]/.test(c) ? .64 : .56), 0) * z;
const fit = (s, w, z = 15) => { s = String(s); if (tw(s, z) <= w) return s; while (s && tw(s + "…", z) > w) s = s.slice(0, -1); return s.trimEnd() + "…"; };
const n1 = x => Math.round(x * 10) / 10;
const T = (x, y, s, c = "", more = "") => `<text x="${n1(x)}" y="${n1(y)}" class="${c}" ${more}>${esc(s)}</text>`;
const say = v => `${v.f.label}, ${v.label}, ${v.t.length ? `테스트 ${v.t.length}개` : "빠진 값"}`;
const dv = v => `data-v="${esc(v.key)}" tabindex="0" role="button" aria-label="${esc(say(v))}"`;
const dt = (E, i) => `data-t="${E.i}|${i}" tabindex="0" role="button" aria-label="${esc("테스트 " + E.tests[i].n)}"`;
const doo = (a, l) => `data-do="${esc(a)}" tabindex="0" role="button" aria-label="${esc(l)}"`;
const svg = (w, h, s, l) => `<svg width="${n1(w)}" height="${n1(h)}" viewBox="0 0 ${n1(w)} ${n1(h)}" role="group" aria-label="${esc(l)}">${s}</svg>`;
const mark = (v, x, y, r, i = 0) => `<circle cx="${n1(x)}" cy="${n1(y)}" r="${r}" class="f${st(v)} a" style="--i:${i}" ${dv(v)}/>`;
const changed = (E, t) => t.m.map(id => E.f[id].v[t.v[id]]);
const seg = (name, opts, cur) => `<span class="seg" role="group">${opts.map(([k, l]) => `<button data-do="${name}:${k}" aria-pressed="${k == cur}">${esc(l)}</button>`).join("")}</span>`;
const KEY = `<p class="key"><span><i class="u"></i>테스트가 쓴 값</span><span><i class="w"></i>빠짐, 추가할 만함</span><span><i class="m"></i>빠짐, 미뤄도 됨</span></p>`;

const App = {
  ep: 0, views: [], cur: null, w: 0, timer: 0,
  // frame "views": all ten side by side. frame "factors": the chosen screen, tab 1 = one of MAIN, tab 2 = always mix.
  frame: "views", MAIN: ["line", "gate", "petal"], main: "line", toTop: false,
  add(v) { v.no = this.views.length + 1; this.views.push(v); },
  stop() { clearInterval(this.timer); this.timer = 0; },
  // where: {root: Document or ShadowRoot, box: element that holds the views, scroller, go(route)}
  start(where) {
    R = where.root; this.where = where;
    where.box.innerHTML = `<nav aria-label="화면 바꾸기"><div class="wrap" id="nav"></div></nav><main class="wrap" id="main"></main><aside id="sheet" hidden aria-live="polite"></aside><div id="tip" role="tooltip"></div>`;
    let rt; this.onSize = () => { clearTimeout(rt); rt = setTimeout(() => { if (this.cur && where.box.isConnected && this.width() !== this.w) this.paint(true); }, 120); };
    addEventListener("resize", this.onSize);
    const pick = e => e.target.closest?.("[data-do],[data-v],[data-t]");
    const act = e => {
      const a = e.target.closest?.("[data-nav]"); if (a && !e.ctrlKey && !e.metaKey && !e.shiftKey) { e.preventDefault(); where.go(a.dataset.nav); return true; }
      const el = pick(e); if (!el) return false;
      if (el.dataset.do) { const [a, ...b] = el.dataset.do.split(":"); this.do(a, b.join(":")); }
      else if (el.dataset.v) { this.cur?.onValue?.(byKey(el.dataset.v)); this.openValue(byKey(el.dataset.v)); }
      else { const [E, t, i] = byT(el.dataset.t); if (this.cur?.onTest) { this.cur.onTest(E, i); this.close(); } else this.openTest(E, i); }
      return true;
    };
    R.addEventListener("click", act);
    R.addEventListener("keydown", e => {
      if (e.key === "Escape") this.close();
      if ((e.key === "Enter" || e.key === " ") && e.target.ownerSVGElement && act(e)) e.preventDefault();
    });
    R.addEventListener("pointermove", e => { if (e.pointerType === "mouse") this.tip(pick(e), e); });
    R.addEventListener("pointerdown", () => this.tip(null));
    where.box.addEventListener("pointerleave", () => this.tip(null));
  },
  end() { this.stop(); removeEventListener("resize", this.onSize); },
  link(id, frame = this.frame) { const r = id === "home" ? "views" : frame + "/" + id; return `href="#/${r}" data-nav="${r}"`; },
  nav() {
    const id = this.cur?.id || "home", on = x => x ? ' aria-current="page"' : "", n = $("#nav");
    n.className = "wrap" + (this.frame === "factors" ? " two" : "");
    n.innerHTML = this.frame === "factors" ? `<a ${this.link(this.main)}${on(id !== "mix")}>조합 보기</a><a ${this.link("mix")}${on(id === "mix")}>직접 조합</a>`
      : `<a ${this.link("home")}${on(id === "home")} aria-label="전체 보기">전체</a>` + this.views.map(v => `<a ${this.link(v.id)}${on(id === v.id)} aria-label="${v.no}번 ${v.name}">${v.no}</a>`).join("");
  },
  // open the mix tab with the values of a test or with one value on top of the baseline
  toMix(E, set) { const m = this.views.find(v => v.id === "mix"); this.setApi(E.i); m.c = {...m.base(E), ...set}; this.toTop = true; this.where.go("factors/mix"); },
  toLine(E, i) { const l = this.views.find(v => v.id === "line"); this.setApi(E.i); l.i = i; this.toTop = true; this.where.go("factors/line"); },
  setApi(e) { if (e === this.ep) return; this.ep = e; this.views.forEach(v => v.reset?.()); },
  width() { return Math.min(1180, (this.where.box.clientWidth || innerWidth) - (this.where.pad || 0) * 2); },
  open(id, frame = "views") {
    this.stop(); this.close(); this.tip(null); this.frame = frame;
    if (frame === "factors") { if (id !== "mix") this.main = id = this.MAIN.includes(id) ? id : "line"; }
    this.cur = this.views.find(v => v.id === id) || null; this.where.box.classList.toggle("wide", this.width() >= 860);
    this.nav();
    if (this.cur) this.paint(); else this.home();
    if (this.toTop) { this.toTop = false; setTimeout(() => { if (this.where.scroller) this.where.scroller.scrollTop = 0; }, 0); }
  },
  home() {
    $("#main").innerHTML = `<h1>같은 테스트 67개를 열 가지로 그렸습니다</h1>
<p class="lead">생성된 테스트 코드에서 거꾸로 뽑은 팩터와 값입니다. 가능한 값 ${TOT.n}개 중 ${TOT.u}개는 테스트가 있고 ${TOT.miss}개가 빠졌습니다. 데이터와 색은 열 가지 모두 같고 보여 주는 방식만 다릅니다.</p>
<div style="margin-top:18px">${KEY}</div>
<div class="cards">${this.views.map(v => `<a ${this.link(v.id)}><svg viewBox="0 0 300 170" aria-hidden="true">${v.thumb()}</svg><div><h2>${v.no}. ${v.name}</h2><p>${v.best}</p></div></a>`).join("")}</div>`
      .replace("67개", FD.reduce((a, E) => a + E.tests.length, 0) + "개");
  },
  paint(still) {
    const v = this.cur, E = FD[this.ep], h = v.head(E), i = v.no - 1, L = this.views, one = this.frame === "factors"; this.w = this.width();
    const top = !one ? `<p class="kind">${v.no}. ${v.name}</p>` : v.id === "mix" ? "" : `<div><span class="seg" role="group" aria-label="보는 방식">${this.MAIN.map(m => { const x = L.find(y => y.id === m); return `<a ${this.link(m)}${x === v ? ' aria-current="page"' : ""}>${x.name}</a>`; }).join("")}</span></div>`;
    const c = cnt(v.both ? ALL : vals(E));
    const foot = one ? `<a class="btn" ${this.link("home")}>열 가지 모두 비교하기</a>`
      : (i ? `<a class="btn" ${this.link(L[i - 1].id)}>‹ ${L[i - 1].name}</a>` : "<span></span>") + (L[i + 1] ? `<a class="btn" ${this.link(L[i + 1].id)}>${L[i + 1].name} ›</a>` : `<a class="btn" ${this.link("home")}>전체 보기</a>`);
    $("#main").innerHTML = `<header class="head">${top}<h1>${esc(h[0])}</h1><p class="lead">${esc(h[1])}</p>
<div class="tools">${v.both ? "" : seg("ep", FD.map((e, i) => [i, e.name]), this.ep)}${v.tools ? v.tools(E) : ""}</div></header>${v.nokey ? "" : KEY}<div id="stage"${still ? ' class="still"' : ""}></div>
<p class="sum">${v.both ? "두 API를 합쳐" : E.name + "(" + E.title + ")에서"} 가능한 값 ${c.n}개, 테스트 있음 ${c.u}개, 빠짐 ${c.miss}개입니다. 빠진 값 중 ${c.w}개는 추가할 만합니다.${!v.both && E.factors.some(f => f.unk) ? " format은 가능한 값의 범위를 알 수 없어 개수에서 뺐습니다." : ""}</p>
<div class="pn">${foot}</div>`;
    v.draw($("#stage"), E, this.w, this.w < 620);
  },
  do(a, b) {
    if (a === "ep") { this.stop(); this.setApi(+b); this.close(); this.paint(); return; }
    if (a === "vmix") { const v = byKey(b); return this.toMix(v.E, {[v.f.id]: v.id}); }
    if (a === "tmix") { const [E, t] = byT(b); return this.toMix(E, t.v); }
    if (a === "tline") { const [E, , i] = byT(b); return this.toLine(E, i); }
    if (a === "close") return this.close();
    this.cur?.on?.(a, b, FD[this.ep]);
  },
  repaint() { const s = this.where.scroller, y = s ? s.scrollTop : 0; this.paint(true); if (s) s.scrollTop = y; },
  tip(el, e) {
    const t = $("#tip"); let s = "";
    if (el?.dataset.v) { const v = byKey(el.dataset.v); s = `${esc(v.label)}<small>${esc(v.f.label)} · ${v.t.length ? `테스트 ${v.t.length}개` : "빠짐, " + VD[v.c][0]}</small>`; }
    else if (el?.dataset.t) { const [E, x] = byT(el.dataset.t); s = `${esc(x.n)}<small>${esc(changed(E, x).map(v => v.f.s + " = " + v.label).join(", ") || "기준값 그대로")}</small>`; }
    else if (el?.dataset.tip) s = esc(el.dataset.tip);
    t.style.opacity = s ? 1 : 0; if (!s) return;
    t.innerHTML = s; const w = t.offsetWidth, h = t.offsetHeight, b = this.where.box.getBoundingClientRect();
    t.style.left = Math.max(4, Math.min(b.width - w - 4, e.clientX - b.left + 14)) + "px"; t.style.top = (e.clientY + h + 24 > innerHeight ? e.clientY - h - 12 : e.clientY + 18) - b.top + "px";
  },
  close() { $("#sheet").hidden = true; },
  sheet(s) { const b = $("#sheet"); b.innerHTML = `<button class="x" data-do="close" aria-label="닫기">✕</button>` + s; b.hidden = false; b.scrollTop = 0; },
  // buttons that carry the open value or test to the other tab; only in the chosen screen
  carry(a, label) { return this.frame === "factors" ? `<div class="tools" style="margin-top:12px"><button class="btn main" data-do="${esc(a)}">${label}</button></div>` : ""; },
  openValue(v) {
    const s = st(v), row = (a, b) => b ? `<dt>${a}</dt><dd>${esc(b)}</dd>` : "", grp = (a, b) => b ? `<div>${row(a, b)}</div>` : "";
    this.sheet(`<p style="color:var(--mute)">${esc(v.E.name)} · ${esc(v.f.label)}</p><h2>${esc(v.label)}</h2><span class="tag ${s}">${s === "u" ? `테스트 ${v.t.length}개` : v.f.unk ? "" : "빠짐 · " + VD[v.c][0]}</span>${this.cur?.id === "mix" ? "" : this.carry("vmix:" + v.key, "직접 조합에 넣어 보기")}<dl>` +
      (s === "u" ? grp("이 값의 처리", v.exp) : grp("직접 돌려 본 결과", v.note) + grp("왜 빈칸인가", v.why)) +
      (s === "u" ? `<div><dt>이 값을 쓴 테스트</dt><dd><ul>${v.t.map(i => `<li><button data-t="${v.E.i}|${i}">${esc(v.E.tests[i].n)}</button></li>`).join("")}</ul></dd></div>` : "") + `</dl>`);
  },
  openTest(E, i) {
    const t = E.tests[i], c = changed(E, t);
    this.sheet(`<p style="color:var(--mute)">${esc(E.name)} 테스트</p><h2 style="overflow-wrap:anywhere;font-size:18px">${esc(t.n)}</h2>${this.cur?.id === "mix" ? this.carry(`tline:${E.i}|${i}`, "노선도에서 보기") : this.carry(`tmix:${E.i}|${i}`, "직접 조합에 넣어 보기")}<dl><div><dt>응답</dt><dd>${esc(t.out)}</dd></div>
<div><dt>기준에서 바꾼 값</dt><dd>${c.length ? `<ul>${c.map(v => `<li><button data-v="${esc(v.key)}">${esc(v.f.label)}: ${esc(v.label)}</button></li>`).join("")}</ul>` : "없음 (기준값 그대로)"}</dd></div>
<div><dt>멈춘 곳</dt><dd>${t.stop ? esc(E.f[t.stop].label) + "에서 거절" : "끝까지 처리됨"}</dd></div>${t.doc ? `<div><dt>코드에 적힌 설명</dt><dd>${esc(t.doc)} (${t.line}번째 줄)</dd></div>` : ""}</dl>`);
  }
};
