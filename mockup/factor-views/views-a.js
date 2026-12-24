// 1 꽃잎, 2 과녁, 3 노선도, 4 관문
{
/* ---------- 1. petals: one flower per factor, one petal per possible value ---------- */
const petal = (R, n) => { const r0 = R * .34, L = R - r0, hw = Math.min(R * .3, R * .72 * Math.tan(Math.min(Math.PI / n, 1)) * .84) * 1.3;
  return `M${n1(r0)},0C${n1(r0 + L * .25)},${n1(-hw)} ${n1(r0 + L * .85)},${n1(-hw)} ${n1(R)},0C${n1(r0 + L * .85)},${n1(hw)} ${n1(r0 + L * .25)},${n1(hw)} ${n1(r0)},0Z`; };
const flower = (f, R, live = true, k = 0) => { const n = f.dom.length, p = petal(R, n);
  return f.dom.map((v, i) => `<g transform="rotate(${n1(-90 + 360 / n * i)})"><path d="${p}" class="f${st(v)} a" style="--i:${k + i * 2}" ${live ? dv(v) : ""}/></g>`).join(""); };
App.add({
  id: "petal", name: "꽃잎", best: "어느 팩터에 빈 값이 많은지 가장 빨리 보입니다.", sort: "flow", foc: null,
  reset() { this.foc = null; },
  head(E) { const l = known(E).map(f => [f, cnt(f.dom)]), full = l.filter(x => !x[1].miss).length, top = [...l].sort((a, b) => b[1].miss - a[1].miss)[0];
    return [`빈 꽃잎이 가장 많은 팩터는 ${top[0].label}입니다`, `꽃 하나가 팩터, 꽃잎 하나가 그 팩터의 값입니다. 모두 채워진 꽃은 ${l.length}송이 중 ${full}송이입니다. 꽃 이름을 누르면 값 목록이 나옵니다.`]; },
  tools() { return seg("psort", [["flow", "처리 순서"], ["miss", "빠진 값 많은 순"]], this.sort); },
  on(a, b) { if (a === "psort") this.sort = b; if (a === "foc") this.foc = b; App.repaint(); if (a === "foc" && App.w < 900) $(".side").scrollIntoView({block: "nearest"}); },
  onValue(v) { this.foc = v.f.id; },
  draw(el, E, W) {
    const two = W >= 900, w = two ? W - 368 : W, cols = w < 560 ? 2 : w < 760 ? 3 : 4, cw = w / cols, R = Math.min(cw / 2 - 10, 92), ch = 2 * R + 74;
    let fs = known(E); if (this.sort === "miss") fs = [...fs].sort((a, b) => cnt(b.dom).miss - cnt(a.dom).miss);
    const foc = E.f[this.foc] || [...fs].sort((a, b) => cnt(b.dom).miss - cnt(a.dom).miss)[0];
    const s = fs.map((f, i) => { const c = cnt(f.dom), x = cw * (i % cols + .5), y = ch * Math.floor(i / cols) + R + 8, on = f === foc;
      return `<g transform="translate(${n1(x)},${n1(y)})">${flower(f, R, true, i * 3)}<g ${doo("foc:" + f.id, f.label + " 값 목록")}><circle r="${n1(R * .29)}" class="card"/>${T(0, 6, `${c.u}/${c.n}`, "mid b s17")}
<rect x="${n1(-cw / 2 + 6)}" y="${n1(R + 8)}" width="${n1(cw - 12)}" height="50" rx="10" class="${on ? "tint" : "hit"}"/>${T(0, R + 29, f.s, "mid b s17")}${T(0, R + 49, c.miss ? `빠짐 ${c.miss}` : "모두 있음", "mid t2")}</g></g>`; }).join("");
    el.innerHTML = `<div class="split ${two ? "two" : ""}"><div>${svg(w, ch * Math.ceil(fs.length / cols) + 4, s, "팩터별 꽃")}</div><div class="side"><h2>${esc(foc.label)}</h2><ul class="vals">${foc.dom.map(v =>
      `<li><button data-v="${esc(v.key)}"><i class="dot ${st(v)}"></i>${esc(v.label)}<span>${v.t.length ? v.t.length + "개" : "빠짐"}</span></button></li>`).join("")}</ul></div></div>`;
  },
  thumb() { const fs = FD[0].factors; return [2, 6, 9].map((k, i) => `<g transform="translate(${55 + i * 95},85)">${flower(fs[[1, 6, 9][i]], 42, false)}</g>`).join(""); }
});

/* ---------- 2. target: distance from the centre = how many factors a test changed ---------- */
const target = (E, S, cx, cy, R, m, live) => {
  const fs = E.factors, one = f => E.tests.map((t, i) => [t, i]).filter(([t]) => t.m.length === 1 && t.m[0] === f.id), gone = f => f.dom.filter(v => st(v) !== "u");
  const wt = fs.map(f => Math.ceil((one(f).length + gone(f).length) / 3) + .9), sum = wt.reduce((a, b) => a + b, 0), gap = .36, k = (2 * Math.PI - gap) / sum;
  const P = (a, r) => [cx + Math.cos(a) * r, cy + Math.sin(a) * r], rr = live ? Math.max(5, Math.min(9, R * .032)) : 3, rows = [.34, .475, .61], mid = {};
  let a = -Math.PI / 2 + gap / 2, s = "", lab = "";
  s += `<circle cx="${cx}" cy="${cy}" r="${n1(R)}" class="card"/><circle cx="${cx}" cy="${cy}" r="${n1(R * .72)}" class="bgf"/><circle cx="${cx}" cy="${cy}" r="${n1(R * .22)}" class="tint"/>`;
  fs.forEach((f, j) => { const a0 = a, a1 = a + wt[j] * k, am = (a0 + a1) / 2; mid[f.id] = am; a = a1;
    for (const q of [a0, ...(j === fs.length - 1 ? [a1] : [])]) { const p = P(q, R * .22), e = P(q, R); s += `<line x1="${n1(p[0])}" y1="${n1(p[1])}" x2="${n1(e[0])}" y2="${n1(e[1])}" class="ln"/>`; }
    const items = [...one(f).map(([t, i]) => ["t", i]), ...gone(f).map(v => ["v", v])];
    items.forEach((it, n) => { const c = Math.floor(n / 3), p = P(a0 + (c + .95) * k, R * rows[n % 3]);
      s += it[0] === "t" ? `<circle cx="${n1(p[0])}" cy="${n1(p[1])}" r="${n1(rr)}" class="fu a" style="--i:${n * 2}" ${live ? dt(E, it[1]) : ""}/>` : live ? mark(it[1], p[0], p[1], n1(rr)) : `<circle cx="${n1(p[0])}" cy="${n1(p[1])}" r="${rr}" class="f${st(it[1])}"/>`; });
    if (!live) return;
    if (m) { const p = P(am, R * .925); lab += T(p[0], p[1] + 5, j + 1, "mid b"); }
    else { const p = P(am, R + 14), c = Math.cos(am); lab += T(p[0], p[1] + 5, f.s, (Math.abs(c) < .25 ? "mid" : c < 0 ? "end" : "") + " b"); }
  });
  let two = 0; E.tests.forEach((t, i) => { if (t.m.length !== 2) return; let [x, y] = t.m.map(q => mid[q]); if (y - x > Math.PI) y -= 2 * Math.PI; if (x - y > Math.PI) x -= 2 * Math.PI;
    if (x > y) [x, y] = [y, x]; const r = R * (.78 + .065 * (two++ % 2)), p = P((x + y) / 2, r), A = P(x, r), B = P(y, r), a2 = P(x, R * .68), b2 = P(y, R * .68);
    s += `<path d="M${a2.map(n1)}L${A.map(n1)}A${n1(r)},${n1(r)} 0 0 1 ${B.map(n1)}L${b2.map(n1)}" class="uL" stroke-width="2"/>`;
    s += `<circle cx="${n1(p[0])}" cy="${n1(p[1])}" r="${n1(rr * 1.25)}" class="fu a" style="--i:40" ${live ? dt(E, i) : ""}/>`; });
  const zero = E.tests.map((t, i) => [t, i]).filter(([t]) => !t.m.length);
  zero.forEach(([t, i], n) => s += `<circle cx="${n1(cx + (n - (zero.length - 1) / 2) * rr * 2.6)}" cy="${n1(cy + (live ? R * .06 : 0))}" r="${n1(rr)}" class="fu a" ${live ? dt(E, i) : ""}/>`);
  if (live) s += T(cx, cy - R * .06, "기준", "mid b") + T(cx, cy - R * .46, "1개", "mid t2 s14") + T(cx, cy - R * .8, "2개", "mid t2 s14");
  return s + lab;
};
App.add({
  id: "target", name: "과녁", best: "테스트가 값을 한 번에 몇 개씩 바꿔 봤는지 보입니다.",
  head(E) { const n = E.tests.length, one = E.tests.filter(t => t.m.length <= 1).length;
    return [`테스트 ${n}개 중 ${one}개는 값을 하나 이하로만 바꿨습니다`, "가운데는 모든 값이 정상인 기준 테스트입니다. 바깥으로 갈수록 기준에서 더 많은 팩터를 바꾼 테스트입니다. 바깥 고리가 비어 있으면 조합 시험이 적다는 뜻입니다."]; },
  draw(el, E, W, m) {
    const R = m ? W / 2 - 1 : Math.min(296, W / 2 - 94), H = m ? W : 2 * R + 68;
    el.innerHTML = svg(W, H, target(E, 0, n1(W / 2), n1(H / 2), R, m, true), "기준 테스트에서 떨어진 정도") + (m ? `<ul class="vals">${E.factors.map((f, i) => { const c = cnt(f.dom); return `<li><button data-do="sec:${f.id}"><b>${i + 1}</b>${esc(f.label)}<span>${f.unk ? "범위 모름" : c.miss ? "빠짐 " + c.miss : "모두 있음"}</span></button></li>`; }).join("")}</ul>` : "");
  },
  on(a, b, E) { const f = E.f[b]; App.sheet(`<h2>${esc(f.label)}</h2><ul class="vals">${f.dom.map(v => `<li><button data-v="${esc(v.key)}"><i class="dot ${st(v)}"></i>${esc(v.label)}<span>${v.t.length ? v.t.length + "개" : "빠짐"}</span></button></li>`).join("")}</ul>`); },
  thumb() { return target(FD[0], 0, 150, 85, 78, true, false); }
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
App.add({
  id: "line", name: "노선도", best: "테스트 하나가 지나간 값의 조합을 따라가 봅니다.", i: 1,
  reset() { this.i = App.ep ? 2 : 1; },
  head(E) { const end = E.tests.filter(t => !t.stop).length;
    return [`거의 모든 테스트가 왼쪽 본선을 타다가 한 번만 벗어납니다`, `가로줄이 팩터, 동그라미가 값, 선이 테스트입니다. 왼쪽 끝이 기준값이고, 선이 끊기면 거기서 거절된 요청입니다. ${E.tests.length}개 중 ${end}개가 끝까지 갑니다. 선이 없는 주황 역이 빠진 값입니다.`]; },
  onTest(E, i) { this.i = i; this.sel(E, true); },
  on(a, b, E) { const n = E.tests.length;
    if (a === "go") { App.stop(); this.i = (this.i + +b + n) % n; }
    if (a === "play") { if (App.timer) App.stop(); else { this.i = (this.i + 1) % n; App.timer = setInterval(() => { this.i = (this.i + 1) % n; this.sel(E, true); }, 2600); } }
    this.sel(E, true); },
  draw(el, E, W, m) {
    if (this.i >= E.tests.length) this.i = 0;
    const lw = m ? 118 : 210, rh = m ? 54 : 58, max = Math.max(...E.factors.map(f => f.dom.length)), step = Math.min(62, (W - lw - 24) / (max - 1)), y0 = 30, r = m ? Math.min(8, step / 2 - 1.5) : 10;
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
    $("#cap").innerHTML = `<div class="tools" style="margin:0 0 10px"><button class="btn" data-do="go:-1" aria-label="이전 테스트">‹</button><button class="btn main" data-do="play:1">${App.timer ? "멈춤" : "차례로 보기"}</button><button class="btn" data-do="go:1" aria-label="다음 테스트">›</button><span>${this.i + 1} / ${E.tests.length}</span></div>
<b>${esc(t.n)}</b><p>${c.length ? "바꾼 값: " + esc(c.map(v => `${v.f.s} = ${v.label}`).join(", ")) : "모두 기준값"}. 응답은 ${esc(t.out)}.</p>${App.carry(`tmix:${E.i}|${this.i}`, "직접 조합에 넣어 보기").replace("btn main", "btn")}`;
  },
  thumb() { const E = FD[0], L = lines(E, 40, 18, 14, 14, false); return L.web + E.factors.map((f, j) => order(f).map(v => `<circle cx="${L.X[f.id][v.id]}" cy="${14 + j * 14}" r="${st(v) === "u" ? 3.4 : 4}" class="f${st(v)}"/>`).join("")).join(""); }
});

/* ---------- 4. gates: a river of tests that narrows wherever a value ends the request ---------- */
App.add({
  id: "gate", name: "관문", best: "요청이 어느 단계에서 거절되는지, 아직 안 열어 본 문이 어디인지 보입니다.",
  head(E) { const end = E.tests.filter(t => !t.stop).length, ex = vals(E).filter(v => !v.cont), c = cnt(ex);
    return [`요청을 거절하는 문 ${c.n}개 중 ${c.miss}개는 아직 안 열어 봤습니다`, `위에서 들어온 테스트 ${E.tests.length}개가 단계마다 빠져나가고 ${end}개가 끝까지 갑니다. 오른쪽 가지가 요청을 끝내는 값이고, 이름 옆 동그라미는 통과하는 값입니다.`]; },
  draw(el, E, W, m) {
    const x0 = 2, bw = m ? 88 : 210, k = bw / E.tests.length, xl = x0 + bw + (m ? 40 : 110), rh = m ? 40 : 38; let y = 34, left = E.tests.length, s = "", river = `M${x0},0H${x0 + bw}`, back = "";
    const over = T(x0 + 10, 24, `${left}개`, "b s17");
    let lab = "";
    E.factors.forEach((f, j) => { const ex = f.dom.filter(v => !v.cont), ok = f.dom.filter(v => v.cont), hx = xl - (m ? 26 : 60), nw = tw(f.s, 17);
      river += `V${y}`; lab += `<line x1="${hx}" x2="${W}" y1="${y}" y2="${y}" class="ln"/>` + T(hx, y + 26, f.s, "b s17");
      const dx = Math.min(24, (W - hx - nw - 18) / ok.length); ok.forEach((v, i) => lab += mark(v, hx + nw + 22 + i * dx, y + 20, 7.5, i));
      let yy = y + 54;
      ex.forEach((v, i) => { const n = v.t.length, s0 = st(v), th = Math.max(3, n * k), xr = x0 + left * k;
        if (n) { back += `<path d="M${n1(xr - th / 2)},${n1(yy - 26)}C${n1(xr)},${yy} ${n1(xr + 10)},${yy} ${xl - 12},${yy}" class="uL" stroke-width="${n1(th)}" stroke-opacity=".45"/>`; left -= n; river += `V${n1(yy - 14)}L${n1(x0 + left * k)},${n1(yy + 2)}`; }
        else back += `<path d="M${n1(xr)},${yy}H${xl - 12}" class="${s0}L"/>`;
        const txt = fit(v.label + (v.exp && !m ? "  →  " + v.exp.replace(/ \(.*/, "") : ""), (W - xl - 16) * (s0 === "u" ? 1 : .94), 16);
        lab += `<g ${dv(v)}><rect x="${xl - 12}" y="${yy - 18}" width="${n1(W - xl + 12)}" height="36" rx="8" class="hit"/><circle cx="${xl - 4}" cy="${yy}" r="8" class="f${s0} a" style="--i:${j * 3 + i}"/>${T(xl + 12, yy + 5.5, txt, "s16 " + (s0 === "u" ? "" : "b"))}</g>`; yy += rh; });
      y = ex.length ? yy - 6 : y + 46; });
    river += `V${y + 46}H${x0}Z`;
    s = back + `<path d="${river}" class="tint"/><path d="M${x0 + 12},44V${y + 30}" class="uL flow" stroke-width="3" stroke-dasharray="6 24" stroke-opacity=".5"/>` + over + lab + T(x0 + left * k + 14, y + 34, `끝까지 간 테스트 ${left}개`, "b s17");
    el.innerHTML = svg(W, y + 50, s, "단계별로 거절되는 테스트"); this.left = left;
  },
  thumb() { let s = `<path d="M40,0H130V34L118,46V74L98,88V112L82,126V170H40Z" class="tint"/>`; [[40, "u", 9], [62, "w", 0], [84, "u", 14], [104, "m", 0], [122, "u", 10], [146, "w", 0]].forEach(([y, c, w], i) => {
    s += w ? `<path d="M${[124, 0, 106, 0, 88][i]},${y - 14}C${[130, 0, 112, 0, 94][i]},${y} 140,${y} 190,${y}" class="uL" stroke-width="${w}" stroke-opacity=".45"/>` : `<path d="M${[0, 120, 0, 100, 0, 84][i]},${y}H190" class="${c}L"/>`; s += `<circle cx="198" cy="${y}" r="7" class="f${c}"/><rect x="212" y="${y - 4}" width="${[50, 36, 58, 44, 30, 52][i]}" height="8" rx="4" class="fg"/>`; }); return s; }
});
}
