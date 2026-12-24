// 열 페이지가 같이 쓰는 부분: 데이터 셈, SVG 도우미, 화면 이동, 상세 창, 말풍선.
// API를 나타내는 표시는 모두 data-a="API 번호", 갈래(코드에 적힌 응답 하나)를 나타내는 표시는 data-o="API 번호:갈래 번호"를 갖는다.
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
// st: n=테스트 없음, p=일부 확인, f=모두 확인, x=측정 안 됨
const sum = l => { const k = l.filter(a => a.st !== "x"), h = k.reduce((s, a) => s + a.h, 0), n = k.reduce((s, a) => s + a.n, 0), c = q => l.filter(a => a.st === q).length;
  return {all: l.length, known: k.length, h, n, pct: n ? Math.round(100 * h / n) : null, none: c("n"), part: c("p"), full: c("f"), unk: c("x"), hit: c("p") + c("f")}; };
DATA.forEach(D => {
  D.apis.forEach((a, i) => { a.i = i; a.n = a.o.length; a.h = a.o.filter(o => o.y).length; a.p01 = a.u ? null : a.h / a.n; a.pct = a.u ? null : Math.round(100 * a.p01); a.st = a.u ? "x" : !a.h ? "n" : a.h === a.n ? "f" : "p"; a.o.forEach((o, k) => { o.a = a; o.i = k; }); });
  D.doms = [...new Set(D.apis.map(a => a.d))].map(d => { const l = D.apis.filter(a => a.d === d); return {d, l, c: sum(l)}; }); D.c = sum(D.apis);
});
const ptxt = a => a.st === "x" ? "?" : a.st === "n" ? "없음" : a.pct + "%";
// 비율(0~1)을 색 단계로
const band = p => p === null ? "x" : p === 0 ? "n" : p < .395 ? 1 : p < .695 ? 2 : p < 1 ? 3 : 4;
const tw = (s, z = 15) => [...String(s)].reduce((a, c) => a + (c.charCodeAt(0) > 0x2e80 ? .89 : /[ .,'·()\-:;|il\/]/.test(c) ? .33 : /[A-Z0-9_→%]/.test(c) ? .66 : .57), 0) * z;
const fit = (s, w, z = 15) => { s = String(s); if (tw(s, z) <= w) return s; while (s && tw(s + "…", z) > w) s = s.slice(0, -1); return s ? s.trimEnd() + "…" : ""; };
const jo = (w, a, b) => { const c = w.charCodeAt(w.length - 1) - 0xac00; return w + (c >= 0 && c % 28 ? a : b); };
const n1 = x => Math.round(x * 10) / 10;
const T = (x, y, s, c = "", more = "") => `<text x="${n1(x)}" y="${n1(y)}" class="${c}" ${more}>${esc(s)}</text>`;
const say = a => `${a.s}, ${a.m} ${a.p}, ${a.st === "x" ? "측정 안 됨" : `응답 ${a.n}가지 중 ${a.h}가지 확인`}`;
const da = a => `data-a="${a.i}" tabindex="0" role="button" aria-label="${esc(say(a))}"`;
const doo = (a, l) => `data-do="${esc(a)}" tabindex="0" role="button" aria-label="${esc(l)}"`;
const svg = (w, h, s, l) => `<svg width="${n1(w)}" height="${n1(h)}" viewBox="0 0 ${n1(w)} ${n1(h)}" role="group" aria-label="${esc(l)}">${s}</svg>`;
const seg = (name, opts, cur) => `<span class="seg" role="group">${opts.map(([k, l]) => `<button data-do="${name}:${k}" aria-pressed="${k == cur}">${esc(l)}</button>`).join("")}</span>`;
const arc = (x, y, r, q) => { if (q >= 1) return `<circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r)}" class="R"/>`; const t = q * 2 * Math.PI, a = [x + r * Math.sin(t), y - r * Math.cos(t)];
  return `<path d="M${n1(x)},${n1(y - r)}A${n1(r)},${n1(r)} 0 ${q > .5 ? 1 : 0} 1 ${a.map(n1)}" class="R"/>`; };
// 고리: 파란 부분이 확인한 비율. 테스트가 없으면 주황 빈 원, 측정 안 됨은 물음표가 든 회색 원.
const ring = (a, x, y, r, i = 0, sw = r * .42) => { const q = r - sw / 2;
  return `<g class="ring a s${a.st}" style="--i:${i}">` + (a.st === "x" ? `<circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r - 1)}" class="fx"/>${r >= 9 ? T(x, y + 5, "?", "mid s14 t2") : ""}` : a.st === "n" ? `<circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r - 1.2)}" class="fn"/>` :
    `<circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(q)}" class="tr" stroke-width="${n1(sw)}"/><g class="uL" stroke-width="${n1(sw)}">${arc(x, y, q, a.p01)}</g>`) + `</g>`; };
const mark = (a, x, y, r, i) => `<g ${da(a)}><circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r + 3)}" class="hit"/>${ring(a, x, y, r, i)}</g>`;
const low = l => [...l].sort((a, b) => (a.p01 ?? 9) - (b.p01 ?? 9) || b.n - a.n || a.i - b.i);
const rows = l => `<ul class="vals">${l.map(a => `<li><button data-a="${a.i}"><i class="dot ${a.st}"></i><span class="nm">${esc(a.s)}</span><span>${ptxt(a)}</span></button></li>`).join("")}</ul>`;
const KEY = D => `<p class="key"><span><i class="f"></i>테스트로 확인</span><span><i class="n"></i>확인 안 됨</span>${D.c.unk ? `<span><i class="x">?</i>측정 안 됨</span>` : ""}</p>`;
const RATE = D => `API ${D.c.known}개 중 ${D.c.hit}개에 테스트가 있습니다`;

const App = {
  ds: 0, views: [], cur: null, w: 0,
  get D() { return DATA[this.ds]; },
  add(v) { v.no = this.views.length + 1; this.views.push(v); },
  start() {
    $("#nav").innerHTML = `<a href="#home" aria-label="전체 보기">전체</a>` + this.views.map(v => `<a href="#${v.id}" aria-label="${v.no}번 ${v.name}">${v.no}</a>`).join("");
    addEventListener("hashchange", () => this.route());
    let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (this.cur && this.width() !== this.w) this.paint(true); }, 120); });
    const pick = e => e.target.closest?.("[data-do],[data-o],[data-a]");
    const act = e => { const el = pick(e); if (!el) return false; const d = el.dataset;
      if (d.do) { const [a, ...b] = d.do.split(":"); this.do(a, b.join(":")); }
      else if (d.o) { const [a, k] = d.o.split(":"); if (this.cur?.onOut) this.cur.onOut(d.o); else this.openApi(this.D.apis[a], +k); }
      else { const a = this.D.apis[d.a]; if (this.cur?.onApi && el.closest("#stage")) this.cur.onApi(a); else this.openApi(a); }
      return true; };
    document.addEventListener("click", act);
    document.addEventListener("keydown", e => { if (e.key === "Escape") this.close(); if ((e.key === "Enter" || e.key === " ") && e.target.ownerSVGElement && act(e)) e.preventDefault(); });
    document.addEventListener("input", e => { const d = e.target.dataset?.in; if (d) this.cur?.input?.(d, e.target.value); });
    document.addEventListener("pointermove", e => { if (e.pointerType === "mouse") this.tip(pick(e), e); });
    document.addEventListener("pointerdown", () => this.tip(null));
    this.route();
  },
  width() { return Math.min(1180, document.documentElement.clientWidth || 360) - 32; },
  route() {
    this.close(); this.tip(null);
    this.cur = this.views.find(v => v.id === location.hash.slice(1)) || null;
    $$("#nav a").forEach(a => a.getAttribute("href") === "#" + (this.cur?.id || "home") ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
    this.cur ? (this.cur.reset?.(this.D), this.paint()) : this.home(); scrollTo(0, 0);
  },
  data() { return `<div class="ds">${seg("ds", DATA.map((D, i) => [i, D.fake ? `가상 ${D.apis.length}개` : `실제 ${D.apis.length}개`]), this.ds)}<p>${this.D.fake ? `<b class="fake">가상 데이터</b> API가 100개를 넘을 때의 모양을 보려고 지어낸 쇼핑몰입니다.` : `<b>spring-petclinic</b>의 /api 주소 전부와 사람이 쓴 블랙박스 테스트 35개입니다.`}</p></div>`; },
  foot(D) { const c = D.c;
    return `<p class="sum"><b>${c.known}개 중 ${c.hit}개</b> API에 테스트가 있고, 응답 <b>${c.n}가지 중 ${c.h}가지(${c.pct}%)</b>를 확인했습니다.${c.unk ? ` 측정 안 된 ${c.unk}개는 비율에서 뺐습니다.` : ""}</p>
<details class="def"><summary>커버리지를 센 방법</summary><p>코드에는 API마다 돌려줄 수 있는 응답이 여러 갈래로 적혀 있습니다. 성공, 없는 번호, 범위를 벗어난 값, 토큰 없음 같은 것들입니다. 그 갈래 중 테스트가 결과까지 확인한 비율을 커버리지로 셌습니다. ${D.fake ? "이 데이터는 갈래와 확인 여부를 모두 지어냈습니다." : "코드와 테스트를 읽고 센 값이며, 테스트를 돌려서 잰 라인이나 브랜치 커버리지가 아닙니다. 프레임워크가 알아서 돌려주는 오류는 세지 않았습니다."}</p></details>`; },
  home() {
    const D = this.D;
    $("#main").innerHTML = `<h1>API 커버리지 시각화 시안 10가지</h1><p class="lead">같은 데이터를 열 가지 방식으로 그렸습니다. 번호를 눌러 넘겨 보고, 그림 속 API를 누르면 어떤 응답이 확인됐고 무엇이 비었는지 나옵니다.</p>${this.data()}
<div class="cards">${this.views.map(v => `<a href="#${v.id}"><svg viewBox="0 0 300 170" aria-hidden="true">${v.thumb(D)}</svg><div><h2>${v.no}. ${v.name}</h2><p>${v.best}</p></div></a>`).join("")}</div>${this.foot(D)}`;
  },
  paint(still) {
    const v = this.cur, D = this.D; if (!v) return this.home(); const W = this.w = this.width(), k = v.no - 1, n = this.views.length, a = this.views[(k + n - 1) % n], b = this.views[(k + 1) % n], [h, l] = v.head(D);
    $("#main").innerHTML = `<div class="head"><p class="kind">${v.no}. ${v.name}</p><h1>${esc(h)}</h1><p class="lead">${esc(l)}</p>${this.data()}</div>${v.tools ? `<div class="tools" id="tools">${v.tools(D)}</div>` : ""}${v.key === false ? "" : KEY(D)}<div id="stage"></div>${this.foot(D)}
<div class="pn"><a class="btn" href="#${a.id}">‹ ${a.no}. ${a.name}</a><a class="btn" href="#${b.id}">${b.no}. ${b.name} ›</a></div>`;
    this.repaint(still);
  },
  repaint(still) {
    const v = this.cur, D = this.D, st = $("#stage"), f = document.activeElement?.dataset, sel = f?.do ? `[data-do="${CSS.escape(f.do)}"]` : f?.a ? `[data-a="${f.a}"]` : f?.o ? `[data-o="${f.o}"]` : f?.in ? `[data-in="${f.in}"]` : null;
    st.classList.toggle("still", !!still); if (v.tools) $("#tools").innerHTML = v.tools(D); v.draw(st, D, this.w, this.w < 640); if (sel) $("#main " + sel)?.focus({preventScroll: true});
  },
  do(a, b) { if (a === "close") return this.close(); if (a === "ds") { this.ds = +b; this.close(); this.cur?.reset?.(this.D); return this.paint(); } if (a === "dom") { const d = this.D.doms[b]; return this.list(d.d, d.l); } this.cur?.on?.(a, b, this.D); },
  tip(el, e) {
    const t = $("#tip"); if (!el || (!el.dataset.a && !el.dataset.o)) { t.style.opacity = 0; return; }
    let s; if (el.dataset.o) { const [i, k] = el.dataset.o.split(":"), a = this.D.apis[i], o = a.o[k]; s = `${esc(o.l)}<small>${esc(a.s)} · ${o.c} · ${o.y ? "확인함" : o.y === null ? "측정 안 됨" : "빈칸"}</small>`; }
    else { const a = this.D.apis[el.dataset.a]; s = `${esc(a.s)} · ${a.st === "x" ? "측정 안 됨" : ptxt(a)}<small>${a.m} ${esc(a.p)}</small>`; }
    t.innerHTML = s; const w = t.offsetWidth, h = t.offsetHeight; t.style.opacity = 1;
    t.style.left = Math.max(8, Math.min(innerWidth - w - 8, e.clientX + 14)) + "px"; t.style.top = (e.clientY + h + 24 > innerHeight ? e.clientY - h - 12 : e.clientY + 18) + "px";
  },
  close() { $("#sheet").hidden = true; },
  sheet(s) { const b = $("#sheet"); b.innerHTML = `<button class="x" data-do="close" aria-label="닫기">✕</button>` + s; b.hidden = false; b.scrollTop = 0; },
  list(t, l) { const c = sum(l); this.sheet(`<h2>${esc(t)}</h2><p class="mut">API ${l.length}개${c.pct === null ? "" : `, 응답 ${c.n}가지 중 ${c.h}가지 확인 (${c.pct}%)`}</p>${rows(low(l))}`); },
  openApi(a, k) { const D = this.D;
    const out = o => `<li class="${o.y ? "f" : o.y === null ? "x" : "n"}${o.i === k ? " cur" : ""}"><i class="dot ${o.y ? "f" : o.y === null ? "x" : "n"}"></i><div><b>${esc(o.l)}</b><small>${o.c} · ${o.y ? `테스트 ${o.t ? o.t.length : o.n}개` : o.y === null ? "측정 안 됨" : "확인하는 테스트 없음"}</small>${o.t?.length ? `<details><summary>테스트 이름</summary>${o.t.map(t => `<code>${esc(D.tests[t].n)}</code>`).join("")}</details>` : ""}</div></li>`;
    this.sheet(`<p class="mut">${esc(a.d)}</p><h2>${esc(a.s)}</h2><p class="path"><b>${a.m}</b> ${esc(a.p)}</p>
<p class="big">${a.st === "x" ? "측정 안 됨" : a.pct + "%"}</p><p class="mut">${a.st === "x" ? `코드에 적힌 응답은 ${a.n}가지인데, 테스트 결과가 들어온 적이 없습니다.` : `응답 ${a.n}가지 중 ${a.h}가지 확인`}</p>
<ul class="outs">${a.o.map(out).join("")}</ul>${a.f ? `<p class="mut src">${esc(a.f)}</p>` : ""}`); }
};
