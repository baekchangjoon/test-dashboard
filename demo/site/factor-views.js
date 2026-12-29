// 팩터 화면 넷: 노선도, 관문, 꽃잎(조합 보기)과 직접 조합. 목업의 시안 3, 4, 1, 7을 옮기고 테스트 코드 링크를 붙였다.
const FactorViews = (() => {
let box, E, cur, go, timer = 0, key = "", last = "line";
const V = {}, MAIN = [["line", "노선도"], ["gate", "관문"], ["petal", "꽃잎"]];
const $ = (s, r = box) => r.querySelector(s), $$ = (s, r = box) => [...r.querySelectorAll(s)];
const VD = {
  catch: ["결함을 잡는 값", "서버 코드를 일부러 망가뜨렸을 때 이 값을 넣은 테스트가 알아챘어요."],
  rule: ["규칙을 묻는 값", "지금 동작이 의도한 규칙인지 확인해야 하는 값이에요."],
  blind: ["구분 안 되는 값", "다른 실패와 똑같은 500이 돌아와 무엇이 막았는지 알 수 없어요."],
  same: ["이미 가 본 길", "기존 테스트와 같은 경로로 처리됐어요."],
  // extract-factors 스킬의 판정은 이름을 그대로 쓴다
  ...Object.fromEntries(["결함 의심", "보강 추천", "규칙 확인 필요", "에러 코드 노출 필요", "같은 경로", "확인 못 함"].map(k => [k, [k]]))};
const WORTH = new Set(["catch", "rule", "결함 의심", "보강 추천", "규칙 확인 필요", "확인 못 함"]);
const gap = v => v.cut ? "넣었지만 앞에서 끝나 닿지 않음" : v.f.unk || !v.c ? "빠짐" : "빠짐 · " + VD[v.c][0];
// u = has a test, w = missing and worth adding, m = missing but can wait
const st = v => v.t.length ? "u" : WORTH.has(v.c) ? "w" : "m";
const known = E => E.factors.filter(f => !f.unk);
const vals = E => known(E).flatMap(f => f.dom);
const cnt = l => ({n: l.length, u: l.filter(v => st(v) === "u").length, miss: l.filter(v => st(v) !== "u").length, w: l.filter(v => st(v) === "w").length});
const tw = (s, z = 15) => [...String(s)].reduce((a, c) => a + (c.charCodeAt(0) > 0x2e80 ? .92 : /[ .,'·()\-:;|il]/.test(c) ? .31 : /[A-Z0-9_→]/.test(c) ? .64 : .56), 0) * z;
const fit = (s, w, z = 15) => { s = String(s); if (tw(s, z) <= w) return s; while (s && tw(s + "…", z) > w) s = s.slice(0, -1); return s.trimEnd() + "…"; };
const n1 = x => Math.round(x * 10) / 10;
const T = (x, y, s, c = "", more = "") => `<text x="${n1(x)}" y="${n1(y)}" class="${c}" ${more}>${esc(s)}</text>`;
const say = v => `${v.f.label}, ${v.label}, ${v.t.length ? `테스트 ${v.t.length}개` : "빠진 값"}`;
const dv = v => `data-v="${esc(v.key)}" tabindex="0" role="button" aria-label="${esc(say(v))}"`;
const dt = (E, i) => `data-t="${i}" tabindex="0" role="button" aria-label="${esc("테스트 " + E.tests[i].n)}"`;
const doo = (a, l) => `data-do="${esc(a)}" tabindex="0" role="button" aria-label="${esc(l)}"`;
const svg = (w, h, s, l) => `<svg width="${n1(w)}" height="${n1(h)}" viewBox="0 0 ${n1(w)} ${n1(h)}" role="group" aria-label="${esc(l)}">${s}</svg>`;
const mark = (v, x, y, r, i = 0) => `<circle cx="${n1(x)}" cy="${n1(y)}" r="${r}" class="f${st(v)} a" style="--i:${i}" ${dv(v)}/>`;
const changed = (E, t) => t.m.map(id => E.f[id].v[t.v[id]]);
const seg = (name, opts, cur) => `<span class="seg" role="group">${opts.map(([k, l]) => `<button data-do="${name}:${k}" aria-pressed="${k == cur}">${esc(l)}</button>`).join("")}</span>`;
const KEY = `<p class="key"><span><i class="u"></i>테스트가 쓴 값</span><span><i class="w"></i>빠짐, 추가할 만함</span><span><i class="m"></i>빠짐, 미뤄도 됨</span></p>`;

const index = () => [...Object.values(FACT).flat(), ...Object.values(FSETS).flat().flatMap(s => s.list || [])].forEach(E => { E.f = {}; E.factors.forEach(f => { E.f[f.id] = f; f.v = {}; f.dom.forEach(v => { f.v[v.id] = v; v.f = f; v.E = E; v.key = `${f.id}|${v.id}`; }); }); });
index();
const byKey = k => { const [f, v] = k.split("|"); return E.f[f].v[v]; };
const stop = () => { clearInterval(timer); timer = 0; };
const W0 = () => Math.max(280, box.clientWidth || width() - 42);
const codeBtn = t => t.u ? `<a class="btn" href="${esc(t.u)}" target="_blank" rel="noopener">테스트 코드 ↗</a>` : "";
const carry = (a, label, more = "") => `<div class="tools" style="margin:12px 0 0"><button class="btn main" data-do="${esc(a)}">${label}</button>${more}</div>`;
/* ---------- 1. petals: one flower per factor, one petal per possible value ---------- */
const petal = (R, n) => { const r0 = R * .34, L = R - r0, hw = Math.min(R * .3, R * .72 * Math.tan(Math.min(Math.PI / n, 1)) * .84) * 1.3;
  return `M${n1(r0)},0C${n1(r0 + L * .25)},${n1(-hw)} ${n1(r0 + L * .85)},${n1(-hw)} ${n1(R)},0C${n1(r0 + L * .85)},${n1(hw)} ${n1(r0 + L * .25)},${n1(hw)} ${n1(r0)},0Z`; };
const flower = (f, R, live = true, k = 0) => { const n = f.dom.length, p = petal(R, n);
  return f.dom.map((v, i) => `<g transform="rotate(${n1(-90 + 360 / n * i)})"><path d="${p}" class="f${st(v)} a" style="--i:${k + i * 2}" ${live ? dv(v) : ""}/></g>`).join(""); };
V.petal = ({ id: "petal", sort: "flow", foc: null,
  reset() { this.foc = null; },
  head(E) { const l = known(E).map(f => [f, cnt(f.dom)]), full = l.filter(x => !x[1].miss).length, top = [...l].sort((a, b) => b[1].miss - a[1].miss)[0];
    return [top && top[1].miss ? `빈 꽃잎이 가장 많은 팩터는 ${top[0].label}예요` : "모든 꽃잎이 채워졌어요", `꽃 하나가 팩터, 꽃잎 하나가 그 팩터의 값이에요. 모두 채워진 꽃은 ${l.length}송이 중 ${full}송이예요. 꽃 이름을 누르면 값 목록이 나와요.`]; },
  tools() { return seg("psort", [["flow", "처리 순서"], ["miss", "빠진 값 많은 순"]], this.sort); },
  on(a, b) { if (a === "psort") this.sort = b; if (a === "foc") this.foc = b; paint(true); if (a === "foc" && W0() < 900) $(".side").scrollIntoView({block: "nearest"}); },
  onValue(v) { this.foc = v.f.id; },
  draw(el, E, W) {
    const two = W >= 900, w = two ? W - 368 : W, cols = w < 560 ? 2 : w < 760 ? 3 : 4, cw = w / cols, R = Math.min(cw / 2 - 10, 92), ch = 2 * R + 74;
    let fs = known(E); if (this.sort === "miss") fs = [...fs].sort((a, b) => cnt(b.dom).miss - cnt(a.dom).miss);
    const foc = E.f[this.foc] || [...fs].sort((a, b) => cnt(b.dom).miss - cnt(a.dom).miss)[0];
    const s = fs.map((f, i) => { const c = cnt(f.dom), x = cw * (i % cols + .5), y = ch * Math.floor(i / cols) + R + 8, on = f === foc;
      return `<g transform="translate(${n1(x)},${n1(y)})">${flower(f, R, true, i * 3)}<g ${doo("foc:" + f.id, f.label + " 값 목록")}><circle r="${n1(R * .29)}" class="cardf"/>${T(0, 6, `${c.u}/${c.n}`, "mid b s17")}
<rect x="${n1(-cw / 2 + 6)}" y="${n1(R + 8)}" width="${n1(cw - 12)}" height="50" rx="10" class="${on ? "tint" : "hit"}"/>${T(0, R + 29, f.s, "mid b s17")}${T(0, R + 49, c.miss ? `빠짐 ${c.miss}` : "모두 있음", "mid t2")}</g></g>`; }).join("");
    el.innerHTML = `<div class="split ${two ? "two2" : ""}"><div>${svg(w, ch * Math.ceil(fs.length / cols) + 4, s, "팩터별 꽃")}</div><div class="side"><h2>${esc(foc.label)}</h2><ul class="vals">${foc.dom.map(v =>
      `<li><button data-v="${esc(v.key)}"><i class="dot ${st(v)}"></i>${esc(v.label)}<span>${v.t.length ? v.t.length + "개" : "빠짐"}</span></button></li>`).join("")}</ul></div></div>`;
  },
});

/* ---------- 3. lines: each test is a route through one value per factor ---------- */
const order = f => [f.v[f.base], ...f.dom.filter(v => v.id !== f.base)];
const lines = (E, x0, step, y0, rh, live) => {
  const X = {}, pts = t => { const p = []; for (const [i, f] of E.factors.entries()) { if (t.v[f.id] == null) break; p.push([X[f.id][t.v[f.id]], y0 + i * rh]); if (t.stop === f.id) break; } return p; };
  E.factors.forEach(f => { X[f.id] = {}; order(f).forEach((v, i) => X[f.id][v.id] = x0 + i * step); });
  const path = p => p.map((q, i) => i ? `C${n1(p[i - 1][0])},${n1(q[1] - rh * .45)} ${n1(q[0])},${n1(q[1] - rh * .55)} ${n1(q[0])},${n1(q[1])}` : `M${n1(q[0])},${n1(q[1])}`).join("");
  const edge = {}; E.tests.forEach(t => { const p = pts(t); p.slice(1).forEach((q, i) => { const k = [p[i][0], p[i][1], q[0], q[1]].join(); edge[k] = (edge[k] || 0) + 1; }); });
  const web = Object.entries(edge).map(([k, n]) => { const [a, b, c, d] = k.split(",").map(Number); return `<path d="${path([[a, b], [c, d]])}" class="uL" stroke-opacity=".38" stroke-width="${n1(live ? 1.6 + Math.sqrt(n) * 1.5 : 1 + Math.sqrt(n) * .7)}"/>`; }).join("");
  return {web, X, pts, path};
};
V.line = ({ id: "line", i: 1,
  reset(E) { this.i = Math.max(0, E.tests.findIndex(t => t.m.length)); },
  head(E) { const n = E.tests.length, end = E.tests.filter(t => !t.stop).length, one = E.tests.filter(t => t.m.length <= 1).length;
    return [n > 3 && one / n > .8 ? "거의 모든 테스트가 왼쪽 본선을 타다가 한 번만 벗어나요" : `테스트 ${n}개가 값을 섞어 가며 지나가요`, `가로줄이 팩터, 동그라미가 값, 선이 테스트예요. 왼쪽 끝이 기준값이고, 선이 끊기면 거기서 거절된 요청이에요. ${n}개 중 ${end}개가 끝까지 가요. 주황 역은 아직 테스트가 없는 값이에요.`]; },
  onTest(E, i) { this.i = i; this.sel(E, true); },
  on(a, b, E) { const n = E.tests.length;
    if (a === "go") { stop(); this.i = (this.i + +b + n) % n; }
    if (a === "play") { if (timer) stop(); else { this.i = (this.i + 1) % n; timer = setInterval(() => { this.i = (this.i + 1) % n; this.sel(E, true); }, 2600); } }
    this.sel(E, true); },
  draw(el, E, W, m) {
    if (this.i >= E.tests.length) this.i = 0;
    const lw = m ? 118 : 210, rh = m ? 54 : 58, max = Math.max(...E.factors.map(f => f.dom.length)), step = Math.min(62, (W - lw - 24) / Math.max(1, max - 1)), y0 = 30, r = m ? Math.min(8, step / 2 - 1.5) : 10;
    this.g = {lw, rh, y0, r, L: lines(E, lw + 12, step, y0, rh, true)};
    const s = E.factors.map((f, j) => `<line x1="0" x2="${W}" y1="${y0 + j * rh + rh / 2}" y2="${y0 + j * rh + rh / 2}" class="ln"/>${T(0, y0 + j * rh - 2, f.s, "b")}`).join("") + this.g.L.web +
      `<g id="route"></g>` + E.factors.map((f, j) => order(f).map((v, i) => mark(v, this.g.L.X[f.id][v.id], y0 + j * rh, r, i)).join("")).join("") + `<g id="names"></g>`;
    el.innerHTML = `<div class="cap" id="cap"></div>` + svg(W, y0 + E.factors.length * rh, s, "테스트 노선도"); this.sel(E, false);
  },
  sel(E, move) {
    const t = E.tests[this.i], {L, rh, y0, lw, r} = this.g, p = L.pts(t), z = p[p.length - 1], c = changed(E, t);
    $("#route").innerHTML = `<path d="${L.path(p)}" pathLength="1" class="kL ${move ? "route" : ""}"/>` + (t.stop ? `<line x1="${n1(z[0] - r - 5)}" x2="${n1(z[0] + r + 5)}" y1="${z[1] + r + 6}" y2="${z[1] + r + 6}" class="kL"/>` : "");
    $("#names").innerHTML = E.factors.map((f, j) => { const v = j < p.length ? f.v[t.v[f.id]] : null, ch = v && c.includes(v);
      return T(0, y0 + j * rh + 17, v ? fit(v.label, lw - 8, 14) : "여기까지 안 옴", "s14 " + (ch ? "b" : "t2")) + (v ? `<circle cx="${n1(p[j][0])}" cy="${p[j][1]}" r="${n1(r + 3)}" class="kL" style="stroke-width:3px;pointer-events:none"/>` : ""); }).join("");
    $("#cap").innerHTML = `<div class="tools" style="margin:0 0 10px"><button class="btn" data-do="go:-1" aria-label="이전 테스트">‹</button><button class="btn main" data-do="play:1">${timer ? "멈춤" : "차례로 보기"}</button><button class="btn" data-do="go:1" aria-label="다음 테스트">›</button><span>${this.i + 1} / ${E.tests.length}</span></div>
<b>${esc(t.n)}</b><p>${c.length ? "바꾼 값: " + esc(c.map(v => `${v.f.s} = ${v.label}`).join(", ")) : "모두 기준값"}. 응답은 ${esc(t.out)}.</p>${carry(`tmix:${this.i}`, "직접 조합에 넣어 보기", codeBtn(t)).replace("btn main", "btn")}`;
  },
});

/* ---------- 4. gates: a river of tests that narrows wherever a value ends the request ---------- */
V.gate = ({ id: "gate",
  head(E) { const end = E.tests.filter(t => !t.stop).length, ex = vals(E).filter(v => !v.cont), c = cnt(ex);
    return [!c.n ? "요청을 거절하는 값이 없어요" : c.miss ? `요청을 거절하는 문 ${c.n}개 중 ${c.miss}개는 아직 안 열어 봤어요` : `요청을 거절하는 문 ${c.n}개를 모두 열어 봤어요`, `위에서 들어온 테스트 ${E.tests.length}개가 단계마다 빠져나가고 ${end}개가 끝까지 가요. 오른쪽 가지가 요청을 끝내는 값이고, 이름 옆 동그라미는 통과하는 값이에요.`]; },
  draw(el, E, W, m) {
    const x0 = 2, bw = m ? 88 : 210, k = bw / E.tests.length, xl = x0 + bw + (m ? 40 : 110), rh = m ? 40 : 38; let y = 34, left = E.tests.length, s = "", river = `M${x0},0H${x0 + bw}`, back = "";
    const over = T(x0 + 10, 24, `${left}개`, "b s17");
    let lab = "";
    E.factors.forEach((f, j) => { const ex = f.dom.filter(v => !v.cont), ok = f.dom.filter(v => v.cont), hx = xl - (m ? 26 : 60), nw = tw(f.s, 17);
      river += `V${y}`; lab += `<line x1="${hx}" x2="${W}" y1="${y}" y2="${y}" class="ln"/>` + T(hx, y + 26, f.s, "b s17");
      const dx = Math.min(24, (W - hx - nw - 18) / ok.length); ok.forEach((v, i) => lab += mark(v, hx + nw + 22 + i * dx, y + 20, 7.5, i));
      let yy = y + 54;
      ex.forEach((v, i) => { const n = E.tests.filter(t => t.stop === f.id && t.v[f.id] === v.id).length, s0 = st(v), th = Math.max(3, n * k), xr = x0 + left * k;
        if (n) { back += `<path d="M${n1(xr - th / 2)},${n1(yy - 26)}C${n1(xr)},${yy} ${n1(xr + 10)},${yy} ${xl - 12},${yy}" class="uL" stroke-width="${n1(th)}" stroke-opacity=".45"/>`; left -= n; river += `V${n1(yy - 14)}L${n1(x0 + left * k)},${n1(yy + 2)}`; }
        else back += `<path d="M${n1(xr)},${yy}H${xl - 12}" class="${s0 === "u" ? "ln" : s0 + "L"}"/>`;
        const txt = fit(v.label + (v.exp && !m ? "  →  " + v.exp.replace(/ \(.*/, "") : ""), (W - xl - 16) * (s0 === "u" ? 1 : .94), 16);
        lab += `<g ${dv(v)}><rect x="${xl - 12}" y="${yy - 18}" width="${n1(W - xl + 12)}" height="36" rx="8" class="hit"/><circle cx="${xl - 4}" cy="${yy}" r="8" class="f${s0} a" style="--i:${j * 3 + i}"/>${T(xl + 12, yy + 5.5, txt, "s16 " + (s0 === "u" ? "" : "b"))}</g>`; yy += rh; });
      y = ex.length ? yy - 6 : y + 46; });
    river += `V${y + 46}H${x0}Z`;
    s = back + `<path d="${river}" class="tint"/><path d="M${x0 + 12},44V${y + 30}" class="uL flow" stroke-width="3" stroke-dasharray="6 24" stroke-opacity=".5"/>` + over + lab + T(x0 + left * k + 14, y + 34, `끝까지 간 테스트 ${left}개`, "b s17");
    el.innerHTML = svg(W, y + 50, s, "단계별로 거절되는 테스트"); this.left = left;
  },
});
const p2 = (E, id) => E.f[id].s;

/* ---------- 7. mix: choose a value per factor and see whether any test does the same ---------- */
const run = (E, c) => { // walk the factors in processing order until a value ends the request
  const seen = {}; let stop = null;
  for (const f of E.factors) { const v = f.v[c[f.id]]; if (f.req && Object.entries(f.req).some(([k, l]) => !l.includes(c[k]))) continue; seen[f.id] = v; if (!v.cont) { stop = v; break; } }
  return {seen, stop}; };
const near = (E, seen) => E.tests.map((t, i) => { const ids = new Set([...Object.keys(seen), ...Object.keys(t.v)]); return [i, [...ids].filter(k => t.v[k] !== seen[k]?.id)]; }).sort((a, b) => a[1].length - b[1].length)[0];
const untried = (E, seen) => E.pairs.filter(p => { const a = seen[p.a], b = seen[p.b]; if (!a || !b) return false; const B = E.f[p.b].dom; return p.c[E.f[p.a].dom.indexOf(a) * B.length + B.indexOf(b)] === 0; });
V.mix = ({ id: "mix", nokey: true, c: null, roll: false,
  reset() { this.c = null; },
  base(E) { return Object.fromEntries(E.factors.map(f => [f.id, f.base])); },
  head() { return ["이 조합을 시험한 테스트가 있을까요?", "팩터마다 값을 골라 보세요. 같은 테스트가 있으면 이름이, 없으면 가장 가까운 테스트와 아직 함께 시험하지 않은 값의 쌍이 나와요."]; },
  on(a, b, E) {
    if (a === "base") this.c = this.base(E);
    if (a === "dice") { let best = null, bs = -1; for (let i = 0; i < 60; i++) { const c = this.base(E), fs = [...E.factors].sort(() => Math.random() - .5).slice(0, 3); fs.forEach(f => { const l = f.dom.filter(v => v.cont && v.id !== f.base); if (l.length) c[f.id] = l[Math.floor(Math.random() * l.length)].id; }); const n = untried(E, run(E, c).seen).length; if (n > bs) { bs = n; best = c; } } this.c = best; this.roll = true; }
    paint(true); this.roll = false;
  },
  draw(el, E, W, m) {
    if (!this.c) this.c = this.base(E);
    const c = this.c, {seen, stop} = run(E, c), [ti, diff] = near(E, seen), un = untried(E, seen), t = E.tests[ti], gone = Object.values(seen).filter(v => st(v) !== "u");
    const exp = stop ? stop.exp || E.tests[stop.t[0]]?.out : null, odd = Object.values(seen).filter(v => v.id !== v.f.base && v.exp).map(v => `${v.f.s}: ${v.exp}`);
    const N = E.factors.length, gw = (W - 32) / N, dots = E.factors.map((f, i) => { const v = seen[f.id], x = gw * (i + .5); return (i ? `<line x1="${n1(x - gw)}" x2="${n1(x)}" y1="18" y2="18" class="${v ? "uL" : "ln"}" stroke-width="4"/>` : ""); }).join("") +
      E.factors.map((f, i) => { const v = seen[f.id], x = gw * (i + .5); return `<circle cx="${n1(x)}" cy="18" r="11" class="${!v ? "bgf" : "f" + st(v)}" ${v ? dv(v) : ""}/>${!v ? `<circle cx="${n1(x)}" cy="18" r="6" class="fg"/>` : v === stop ? `<path d="M${n1(x - 4.5)},13.5l9,9m0,-9l-9,9" class="kL" style="stroke-width:3px"/>` : ""}`; }).join("");
    el.innerHTML = `<div class="cap" aria-live="polite">${svg(W - 32, 36, dots, "요청이 지나는 단계")}<h2 style="margin-top:12px">${diff.length ? "같은 테스트가 없어요" : "같은 테스트가 있어요"}</h2>
<p>${stop ? `${esc(stop.f.label)}에서 거절돼요.${exp ? ` 예상 응답은 ${esc(exp)}예요.` : ""}` : `끝까지 처리될 조합이에요.${odd.length ? " " + esc(odd.join(", ")) + "." : ""}`}</p>
<p style="color:var(--ink)">${diff.length ? "가장 가까운 테스트" : "테스트"}: <button data-t="${ti}" style="border:0;background:none;padding:6px 0;text-align:left;text-decoration:underline;font-weight:600;overflow-wrap:anywhere">${esc(t.n)}</button>${diff.length ? `<br>다른 점: ${esc(diff.map(k => p2(E, k)).join(", "))}` : ""}</p>
${gone.length ? `<p style="color:var(--ink)"><b>어떤 테스트도 안 쓴 값:</b> ${esc(gone.map(v => v.f.s + " = " + v.label).join(", "))}</p>` : ""}
${un.length ? `<p style="color:var(--ink)"><b>함께 시험한 적 없는 쌍 ${un.length}개:</b> ${esc(un.slice(0, 4).map(p => `${p2(E, p.a)} × ${p2(E, p.b)}`).join(", "))}${un.length > 4 ? " 등" : ""}</p>` : ""}
<div class="tools"><button class="btn main" data-do="dice:1">안 해 본 조합 뽑기</button><button class="btn" data-do="base:1">기준값으로</button></div></div>
<div class="mix">${E.factors.map(f => { const v = f.v[c[f.id]]; return `<label class="${seen[f.id] ? "" : "cut "}${st(v) !== "u" ? "gap" : v.id !== f.base ? "chg" : ""}${this.roll ? " roll" : ""}">${esc(f.label)}${seen[f.id] ? "" : " (여기까지 안 옴)"}<select id="mx-${f.id}">${f.dom.map(o => `<option value="${esc(o.id)}"${o === v ? " selected" : ""}>${esc(o.label)}${st(o) === "u" ? "" : " (빠진 값)"}</option>`).join("")}</select></label>`; }).join("")}</div>`;
    $$(".mix select", el).forEach(x => x.onchange = () => { this.c[x.id.slice(3)] = x.value; paint(true); $("#" + x.id).focus({preventScroll: true}); });
  },
});

const paint = still => { const v = cur, h = v.head(E), one = v.id === "mix", c = cnt(vals(E)), W = W0(), f = document.activeElement?.dataset?.do;
  box.innerHTML = `${one ? "" : `<span class="seg" role="group" aria-label="보는 방식">${MAIN.map(([k, n]) => `<button data-do="view:${k}" aria-pressed="${k === v.id}">${n}</button>`).join("")}</span>`}<h2 style="margin-top:${one ? 0 : 16}px">${esc(h[0])}</h2><p class="lead">${esc(h[1])}</p><div class="tools">${v.tools ? v.tools(E) : ""}</div>${v.nokey ? "" : KEY}<div class="stage${still ? " still" : ""}"></div>
<p class="sum">가능한 값 ${c.n}개, 테스트 있음 ${c.u}개, 빠짐 ${c.miss}개예요.${c.w ? ` 빠진 값 중 ${c.w}개는 추가할 만해요.` : ""}${E.factors.some(f => f.unk) ? " 가능한 값의 범위를 모르는 팩터는 개수에서 뺐어요." : ""}</p>`;
  v.draw($(".stage"), E, W, W < 620); if (f) $(`[data-do="${CSS.escape(f)}"]`)?.focus({preventScroll: true}); };
const onDo = (a, b) => { if (a === "view") return go(b);
  if (a === "vmix") { const v = byKey(b); closeSheet(); V.mix.c = {...V.mix.base(E), [v.f.id]: v.id}; return go("mix"); }
  if (a === "tmix") { closeSheet(); V.mix.c = {...V.mix.base(E), ...E.tests[b].v}; return go("mix"); }
  if (a === "tline") { closeSheet(); V.line.i = +b; return go("line"); }
  cur.on?.(a, b, E); };
const where = u => u.replace(/^.*\//, "").replace("#L", " ").replace("-L", "~") + "줄";
const row = (a, b) => b ? `<div><dt>${a}</dt><dd>${esc(b)}</dd></div>` : "";
const openValue = v => { const s = st(v), t = i => E.tests[i];
  openSheet(`<p class="mut">${esc(v.f.label)}</p><h2>${esc(v.label)}</h2><span class="tag ${s}">${s === "u" ? `테스트 ${v.t.length}개` : gap(v)}</span>${cur.id === "mix" ? "" : carry("vmix:" + v.key, "직접 조합에 넣어 보기")}<dl>${s === "u" ? row("이 값의 처리", v.exp) : row("직접 돌려 본 결과", v.note) + row("왜 빈칸인가", v.why) + row("기대하는 응답", v.want) + row("코드를 읽고 예상한 결과", v.guess) + row("이렇게 확인해요", v.ask)}${s === "u" ? `<div><dt>이 값을 쓴 테스트</dt><dd><ul>${v.t.map(i => `<li><button data-t="${i}">${esc(t(i).n)}</button>${t(i).u ? `<a href="${esc(t(i).ev?.[v.f.id]?.[0] || t(i).u)}" target="_blank" rel="noopener" aria-label="${esc(t(i).n)} 테스트 코드">코드${t(i).ev?.[v.f.id]?.[1] === "추정" ? "(추정)" : ""} ↗</a>` : ""}</li>`).join("")}</ul></dd></div>` : ""}${v.u ? `<div><dt>이 값을 처리하는 코드</dt><dd><a class="code" href="${esc(v.u)}" target="_blank" rel="noopener">${esc(where(v.u))} ↗</a></dd></div>` : ""}</dl>`); };
const openTest = i => { const t = E.tests[i], c = changed(E, t);
  openSheet(`<p class="mut">테스트${t.bad ? " · 마지막 실행에서 실패" : ""}</p><h2 style="overflow-wrap:anywhere;font-size:19px">${esc(t.n)}</h2>${cur.id === "mix" ? carry("tline:" + i, "노선도에서 보기", codeBtn(t)) : carry("tmix:" + i, "직접 조합에 넣어 보기", codeBtn(t))}<dl>${row("응답", t.out)}<div><dt>기준에서 바꾼 값</dt><dd>${c.length ? `<ul>${c.map(v => `<li><button data-v="${esc(v.key)}">${esc(v.f.label)}: ${esc(v.label)}</button></li>`).join("")}</ul>` : "없음 (기준값 그대로)"}</dd></div>${row("멈춘 곳", t.stop ? E.f[t.stop].label + "에서 거절" : "끝까지 처리됨")}${row("코드에 적힌 설명", t.doc)}</dl>`); };
const act = e => { const el = e.target.closest?.("[data-do],[data-v],[data-t]"); if (!el) return false; const d = el.dataset;
  if (d.do) { const [a, ...b] = d.do.split(":"); onDo(a, b.join(":")); } else if (d.v) { cur.onValue?.(byKey(d.v)); openValue(byKey(d.v)); } else if (cur.onTest && !el.closest("#sheet")) cur.onTest(E, +d.t); else if (cur.onTest) { closeSheet(); cur.onTest(E, +d.t); } else openTest(+d.t);
  return true; };
const mount = (b, e, view, g, k) => { stop(); box = b; E = e; go = g; if (k + e.id !== key) { key = k + e.id; Object.values(V).forEach(v => v.reset?.(E)); } cur = V[view]; if (view !== "mix") last = view; paint();
  b.addEventListener("click", act); b.addEventListener("keydown", x => { if ((x.key === "Enter" || x.key === " ") && x.target.ownerSVGElement && act(x)) x.preventDefault(); });
  b.addEventListener("pointermove", x => { if (x.pointerType !== "mouse") return; const el = x.target.closest?.("[data-v],[data-t]"); if (!el) return hideTip();
    if (el.dataset.v) { const v = byKey(el.dataset.v); tipAt(`${esc(v.label)}<small>${esc(v.f.label)} · ${v.t.length ? `테스트 ${v.t.length}개` : v.cut ? gap(v) : "빠짐" + (v.c ? ", " + VD[v.c][0] : "")}</small>`, x.clientX, x.clientY); }
    else { const t = E.tests[el.dataset.t]; tipAt(`${esc(t.n)}<small>${esc(changed(E, t).map(v => v.f.s + " = " + v.label).join(", ") || "기준값 그대로")}</small>`, x.clientX, x.clientY); } });
  b.addEventListener("pointerleave", hideTip); document.querySelector("#sheet").onclick = act; };
/* ---------- 작은 그림: API 탭의 목록에서 API마다 한 장씩 ---------- */
const mini = (E, view, W, H) => { const F = E.factors, n = F.length, rh = H / n; let s = "";
  if (view === "petal") { let c = 1; while (Math.min(W / c, H / Math.ceil(n / c)) < Math.min(W / (c + 1), H / Math.ceil(n / (c + 1)))) c++; const w = W / c, h = H / Math.ceil(n / c), R = Math.min(w, h) / 2 - 1;
    s = F.map((f, i) => `<g transform="translate(${n1(w * (i % c + .5))},${n1(h * (Math.floor(i / c) + .5))})">${flower(f, R, false)}</g>`).join(""); }
  else if (view === "gate") { const bw = W * .42, k = bw / Math.max(1, E.tests.length); let left = E.tests.length, d = `M0,0H${n1(bw)}`;
    F.forEach((f, j) => { const ex = f.dom.filter(v => !v.cont), y0 = j * rh; ex.forEach((v, i) => { const y = y0 + rh * (i + .5) / ex.length, out = E.tests.filter(t => t.stop === f.id && t.v[f.id] === v.id).length, x = left * k; left -= out; d += `V${n1(y)}H${n1(left * k)}`;
      s += `<path d="M${n1(x)},${n1(y)}H${n1(W - 8)}" class="${v.t.length ? "uL" : "mL"}" stroke-width="${n1(Math.max(1, Math.min(out * k, rh / ex.length, 7)))}" stroke-opacity=".5"/><circle cx="${n1(W - 5)}" cy="${n1(y)}" r="${n1(Math.min(3.6, rh / ex.length / 2 - .4))}" class="f${st(v)}"/>`; }); });
    s = `<path d="${d}V${H}H0Z" class="tint"/>` + s; }
  else { const max = Math.max(...F.map(f => f.dom.length)), step = Math.min(26, (W - 14) / Math.max(1, max - 1)), L = lines(E, 7, step, rh / 2, rh, false), r = Math.min(6, step / 2 - .6, rh / 2 - .5);
    s = L.web + F.map((f, j) => order(f).map(v => `<circle cx="${n1(L.X[f.id][v.id])}" cy="${n1(rh * (j + .5))}" r="${n1(r)}" class="f${st(v)}"/>`).join("")).join(""); }
  return `<svg viewBox="0 0 ${W} ${H}" aria-hidden="true">${s}</svg>`; };
return {mount, stop, st, mini, MAIN, count: E => cnt(vals(E)), get last() { return last; }, set last(v) { last = v; }};
})();
