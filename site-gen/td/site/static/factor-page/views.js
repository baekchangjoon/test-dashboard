// 조합 보기의 세 화면: 노선도, 관문, 꽃잎
{
/* ---------- 노선도: 테스트 하나가 팩터마다 값 하나씩을 지나가는 길 ---------- */
const order = f => [f.v[f.base], ...f.dom.filter(v => v.id !== f.base)];
const lines = (E, x0, step, y0, rh) => {
  const X = {}, pts = t => E.factors.flatMap((f, i) => t.v[f.id] == null ? [] : [[X[f.id][t.v[f.id]], y0 + i * rh, f.id]]);
  E.factors.forEach(f => { X[f.id] = {}; order(f).forEach((v, i) => X[f.id][v.id] = x0 + i * step); });
  const path = p => p.map((q, i) => i ? `C${n1(p[i - 1][0])},${n1(q[1] - rh * .45)} ${n1(q[0])},${n1(q[1] - rh * .55)} ${n1(q[0])},${n1(q[1])}` : `M${n1(q[0])},${n1(q[1])}`).join("");
  const edge = {}; E.tests.forEach(t => { const p = pts(t); p.slice(1).forEach((q, i) => { const k = [p[i][0], p[i][1], q[0], q[1]].join(); edge[k] = (edge[k] || 0) + 1; }); });
  const web = Object.entries(edge).map(([k, n]) => { const [a, b, c, d] = k.split(",").map(Number); return `<path d="${path([[a, b], [c, d]])}" class="uL" stroke-opacity=".38" stroke-width="${n1(Math.min(14, 1.6 + Math.sqrt(n) * 1.5))}"/>`; }).join("");
  return {web, X, pts, path};
};
const first = E => Math.max(0, E.tests.findIndex(t => t.m.length));
App.add({
  id: "line", name: "노선도", i: null,
  reset() { this.i = null; },
  head(E) { const n = E.tests.length, end = E.tests.filter(t => !t.stop).length, one = E.tests.filter(t => t.m.length <= 1).length;
    const h = n < 5 ? `테스트 ${n}개가 지나간 길입니다` : one / n >= .8 ? "거의 모든 테스트가 왼쪽 본선을 타다가 한 번만 벗어납니다" : `테스트 ${n}개 중 ${n - one}개가 값을 둘 이상 바꿉니다`;
    return [h, `가로줄이 팩터, 동그라미가 값, 선이 테스트입니다. 왼쪽 끝이 기준값이고, 선이 끊기면 거기서 끝난 요청입니다. ${n}개 중 ${end}개가 끝까지 갑니다.${cnt(vals(E)).miss ? " 선이 없는 주황 역이 빠진 값입니다." : ""}${E.methods < n ? ` 한 테스트가 확인하는 요청이 여럿이면 나눠 세었습니다(테스트 메서드 ${E.methods}개).` : ""}`]; },
  onTest(E, i) { this.i = i; this.sel(E, true); },
  on(a, b, E) { const n = E.tests.length;
    if (a === "go") { App.stop(); this.i = (this.i + +b + n) % n; }
    if (a === "play") { if (App.timer) App.stop(); else { this.i = (this.i + 1) % n; App.timer = setInterval(() => { this.i = (this.i + 1) % n; this.sel(E, true); }, 2600); } }
    this.sel(E, true); },
  draw(el, E, W, m) {
    if (this.i == null || this.i >= E.tests.length) this.i = first(E);
    const lw = m ? 118 : 210, rh = m ? 54 : 58, max = Math.max(2, ...E.factors.map(f => f.dom.length)), step = Math.min(62, (W - lw - 24) / (max - 1)), y0 = 30, r = m ? Math.max(3, Math.min(8, step / 2 - 1.5)) : Math.max(4, Math.min(10, step / 2 - 2));
    this.g = {lw, rh, y0, r, L: lines(E, lw + 12, step, y0, rh)};
    const s = E.factors.map((f, j) => `<line x1="0" x2="${W}" y1="${y0 + j * rh + rh / 2}" y2="${y0 + j * rh + rh / 2}" class="ln"/>${T(0, y0 + j * rh - 2, fit(f.s, lw - 14), "b")}`).join("") + this.g.L.web +
      `<g id="route"></g>` + E.factors.map((f, j) => order(f).map((v, i) => mark(v, this.g.L.X[f.id][v.id], y0 + j * rh, r, i)).join("")).join("") + `<g id="names"></g>`;
    el.innerHTML = `<div class="cap" id="cap"></div>` + svg(W, y0 + E.factors.length * rh, s, "테스트 노선도"); this.sel(E, false);
  },
  sel(E, move) {
    const t = E.tests[this.i], {L, rh, y0, lw, r} = this.g, p = L.pts(t), at = Object.fromEntries(p.map(q => [q[2], q])), z = p[p.length - 1], last = E.factors.findIndex(f => f.id === z[2]), c = changed(E, t);
    $("#route").innerHTML = `<path d="${L.path(p)}" pathLength="1" class="kL ${move ? "route" : ""}"/>` + (t.stop ? `<line x1="${n1(z[0] - r - 5)}" x2="${n1(z[0] + r + 5)}" y1="${z[1] + r + 6}" y2="${z[1] + r + 6}" class="kL"/>` : "");
    $("#names").innerHTML = E.factors.map((f, j) => { const q = at[f.id], v = q && f.v[t.v[f.id]];
      return T(0, y0 + j * rh + 17, v ? fit(v.label, lw - 8, 14) : j < last || !t.stop ? "해당 없음" : "여기까지 안 옴", "s14 " + (v && c.includes(v) ? "b" : "t2")) + (v ? `<circle cx="${n1(q[0])}" cy="${q[1]}" r="${n1(r + 3)}" class="kL" style="stroke-width:3px;pointer-events:none"/>` : ""); }).join("");
    $("#cap").innerHTML = `<div class="tools" style="margin:0 0 10px"><button class="btn" data-do="go:-1" aria-label="이전 테스트">‹</button><button class="btn main" data-do="play:1">${App.timer ? "멈춤" : "차례로 보기"}</button><button class="btn" data-do="go:1" aria-label="다음 테스트">›</button><span>${this.i + 1} / ${E.tests.length}</span></div>
<b>${A(t.url, t.n)}</b><p>${c.length ? "바꾼 값: " + esc(c.map(v => `${v.f.s} = ${v.label}`).join(", ")) : "모두 기준값"}. 응답은 ${esc(t.out)}.</p><div class="tools" style="margin-top:12px"><button class="btn" data-do="tmix:${E.i}|${this.i}">직접 조합에 넣어 보기</button></div>`;
  }
});

/* ---------- 관문: 요청을 끝내는 값마다 가늘어지는 테스트의 강 ---------- */
App.add({
  id: "gate", name: "관문",
  head(E) { const n = E.tests.length, end = E.tests.filter(t => !t.stop).length, c = cnt(vals(E).filter(v => !v.cont));
    return [!c.n ? "요청을 끝내는 값이 없습니다" : c.miss ? `요청을 끝내는 문 ${c.n}개 중 ${c.miss}개는 아직 안 열어 봤습니다` : `요청을 끝내는 문 ${c.n}개를 모두 열어 봤습니다`,
      `위에서 들어온 테스트 ${n}개가 단계마다 빠져나가고 ${end}개가 끝까지 갑니다. 오른쪽 가지가 요청을 끝내는 값이고, 이름 옆 동그라미는 통과하는 값입니다.`]; },
  draw(el, E, W, m) {
    const N = E.tests.length, x0 = 2, k = Math.min(m ? 20 : 30, (m ? 88 : 210) / N), bw = N * k, xl = x0 + bw + (m ? 40 : 110), rh = m ? 40 : 38; let y = 34, left = N, river = `M${x0},0H${x0 + bw}`, back = "", lab = "";
    const over = T(x0 + 10, 24, `${N}개`, "b s17");
    E.factors.forEach((f, j) => { const ex = f.dom.filter(v => !v.cont), ok = f.dom.filter(v => v.cont), hx = xl - (m ? 26 : 60), name = fit(f.s, (W - hx) * .6, 17), nw = tw(name, 17);
      river += `V${y}`; lab += `<line x1="${hx}" x2="${W}" y1="${y}" y2="${y}" class="ln"/>` + T(hx, y + 26, name, "b s17");
      const dx = Math.min(24, (W - hx - nw - 30) / Math.max(1, ok.length - 1)); ok.forEach((v, i) => lab += mark(v, hx + nw + 22 + i * dx, y + 20, Math.min(7.5, Math.max(3, dx / 2 - 1)), i));
      let yy = y + 54;
      ex.forEach((v, i) => { const n = v.t.length, s0 = st(v), th = Math.max(3, n * k), xr = x0 + left * k;
        if (n) { back += `<path d="M${n1(xr - th / 2)},${n1(yy - 26)}C${n1(xr)},${yy} ${n1(xr + 10)},${yy} ${n1(xl - 12)},${yy}" class="uL" stroke-width="${n1(Math.min(th, rh))}" stroke-opacity=".45"/>`; left -= n; river += `V${n1(yy - 14)}L${n1(x0 + left * k)},${n1(yy + 2)}`; }
        else back += `<path d="M${n1(xr)},${yy}H${n1(xl - 12)}" class="${s0}L"/>`;
        const txt = fit(v.label + (s0 === "u" && v.exp && !m ? "  →  " + v.exp : ""), (W - xl - 16) * (s0 === "u" ? 1 : .94), 16);
        lab += `<g ${dv(v)}><rect x="${n1(xl - 12)}" y="${yy - 18}" width="${n1(W - xl + 12)}" height="36" rx="8" class="hit"/><circle cx="${n1(xl - 4)}" cy="${yy}" r="8" class="f${s0} a" style="--i:${j * 3 + i}"/>${T(xl + 12, yy + 5.5, txt, "s16 " + (s0 === "u" ? "" : "b"))}</g>`; yy += rh; });
      y = ex.length ? yy - 6 : y + 46; });
    river += `V${y + 46}H${x0}Z`;
    el.innerHTML = svg(W, y + 50, back + `<path d="${river}" class="tint"/>` + (left ? `<path d="M${x0 + Math.min(12, left * k / 2)},44V${y + 30}" class="uL flow" stroke-width="3" stroke-dasharray="6 24" stroke-opacity=".5"/>` : "") + over + lab + T(x0 + left * k + 14, y + 34, `끝까지 간 테스트 ${left}개`, "b s17"), "단계별로 끝나는 테스트");
  }
});

/* ---------- 꽃잎: 팩터마다 꽃 하나, 가능한 값마다 꽃잎 하나 ---------- */
const petal = (R, n) => { const r0 = R * .34, L = R - r0, hw = Math.min(R * .3, R * .72 * Math.tan(Math.min(Math.PI / n, 1)) * .84) * 1.3;
  return `M${n1(r0)},0C${n1(r0 + L * .25)},${n1(-hw)} ${n1(r0 + L * .85)},${n1(-hw)} ${n1(R)},0C${n1(r0 + L * .85)},${n1(hw)} ${n1(r0 + L * .25)},${n1(hw)} ${n1(r0)},0Z`; };
const flower = (f, R, k) => { const n = f.dom.length, p = petal(R, n);
  return f.dom.map((v, i) => `<g transform="rotate(${n1(-90 + 360 / n * i)})"><path d="${p}" class="f${st(v)} a" style="--i:${k + i * 2}" ${dv(v)}/></g>`).join(""); };
const byMiss = l => [...l].sort((a, b) => cnt(b.dom).miss - cnt(a.dom).miss);
App.add({
  id: "petal", name: "꽃잎", sort: "flow", foc: null,
  reset() { this.foc = null; },
  head(E) { const l = known(E), full = l.filter(f => !cnt(f.dom).miss).length;
    return [full === l.length ? "모든 꽃잎이 채워졌습니다" : `빈 꽃잎이 가장 많은 팩터는 ${byMiss(l)[0].label}입니다`, `꽃 하나가 팩터, 꽃잎 하나가 그 팩터의 값입니다. 모두 채워진 꽃은 ${l.length}송이 중 ${full}송이입니다. 꽃 이름을 누르면 값 목록이 나옵니다.`]; },
  tools() { return seg("psort", [["flow", "처리 순서"], ["miss", "빠진 값 많은 순"]], this.sort); },
  on(a, b) { if (a === "psort") this.sort = b; if (a === "foc") this.foc = b; App.paint(true); if (a === "foc" && App.w < 900) $(".side").scrollIntoView({block: "nearest"}); },
  onValue(v) { this.foc = v.f.id; },
  draw(el, E, W) {
    const two = W >= 900, w = two ? W - 368 : W, cols = w < 560 ? 2 : w < 760 ? 3 : 4, cw = w / cols, R = Math.min(cw / 2 - 10, 92), ch = 2 * R + 74;
    const fs = this.sort === "miss" ? byMiss(known(E)) : known(E), foc = E.f[this.foc] || byMiss(fs)[0]; if (!foc) return;
    const s = fs.map((f, i) => { const c = cnt(f.dom), x = cw * (i % cols + .5), y = ch * Math.floor(i / cols) + R + 8;
      return `<g transform="translate(${n1(x)},${n1(y)})">${flower(f, R, i * 3)}<g ${doo("foc:" + f.id, f.label + " 값 목록")}><circle r="${n1(R * .29)}" class="card"/>${T(0, 6, `${c.u}/${c.n}`, "mid b s17")}
<rect x="${n1(-cw / 2 + 6)}" y="${n1(R + 8)}" width="${n1(cw - 12)}" height="50" rx="10" class="${f === foc ? "tint" : "hit"}"/>${T(0, R + 29, fit(f.s, cw - 16, 17), "mid b s17")}${T(0, R + 49, c.miss ? `빠짐 ${c.miss}` : "모두 있음", "mid t2")}</g></g>`; }).join("");
    el.innerHTML = `<div class="split ${two ? "two" : ""}"><div>${svg(w, ch * Math.ceil(fs.length / cols) + 4, s, "팩터별 꽃")}</div><div class="side"><h2>${esc(foc.label)}</h2><ul class="vals">${foc.dom.map(v =>
      `<li><button data-v="${esc(v.key)}"><i class="dot ${st(v)}"></i>${esc(v.label)}<span>${v.t.length ? v.t.length + "개" : st(v) === "x" ? "" : "빠짐"}</span></button></li>`).join("")}</ul></div></div>`;
  }
});
}
