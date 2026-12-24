// 8 채움 곡선, 9 API 거울, 10 분류함
{
/* ---------- 8. fill: how many of the possible values are covered after each test ---------- */
const uk = t => E => Object.entries(t.v).filter(([k]) => !E.f[k].unk).map(([k, v]) => E.f[k].v[v]);
const play = (E, mode) => { // order of tests and the new values each one adds
  const left = E.tests.map((t, i) => i), done = new Set(), out = [];
  while (left.length) { let b = 0; if (mode === "fast") { let bn = -1; left.forEach((i, x) => { const n = uk(E.tests[i])(E).filter(v => !done.has(v)).length; if (n > bn) { bn = n; b = x; } }); }
    const i = left.splice(b, 1)[0], add = [...new Set(uk(E.tests[i])(E).filter(v => !done.has(v)))]; add.forEach(v => done.add(v)); out.push({i, add, sum: done.size}); }
  return out; };
const curve = (E, seq, W, H, x0, live) => {
  const all = vals(E).length, gap = vals(E).filter(v => st(v) !== "u").sort((a, b) => (st(a) === "w" ? 0 : 1) - (st(b) === "w" ? 0 : 1)), N = seq.length + gap.length, top = live ? 34 : 14, bot = H - (live ? 34 : 14);
  const X = i => x0 + i * (W - x0 - (live ? 12 : 14)) / N, Y = n => bot - n / all * (bot - top); let d = `M${n1(X(0))},${bot}`, p = 0;
  seq.forEach((q, i) => { d += `V${n1(Y(q.sum))}H${n1(X(i + 1))}`; p = q.sum; });
  let g = `M${n1(X(seq.length))},${n1(Y(p))}`; gap.forEach((v, i) => g += `V${n1(Y(p + i + 1))}H${n1(X(seq.length + i + 1))}`);
  return {all, gap, X, Y, bot, top, d, g, p}; };
App.add({
  id: "fill", name: "채움 곡선", best: "테스트가 하나씩 늘 때 새 값이 얼마나 채워지는지 보입니다.", mode: "file", k: null,
  reset() { this.k = null; },
  head(E) { const f = play(E, "fast"), need = f.filter(q => q.add.length).length;
    return [`테스트를 하나 더해도 새 값은 거의 하나씩만 늘어납니다`, `계단 하나가 테스트 하나이고, 높이가 지금까지 써 본 값의 수입니다. ${need < E.tests.length ? `테스트 ${E.tests.length}개 중 ${need}개만 있어도 같은 값을 모두 씁니다.` : `테스트 ${need}개가 모두 새 값을 하나 이상 더합니다.`} 주황 계단은 빠진 값을 마저 넣었을 때입니다.`]; },
  tools() { return seg("fmode", [["file", "파일 순서"], ["fast", "빨리 채우는 순서"]], this.mode); },
  on(a, b, E) { const N = E.tests.length + cnt(vals(E)).miss;
    if (a === "fmode") { App.stop(); this.mode = b; this.k = null; return App.repaint(); }
    if (a === "play") { if (App.timer) App.stop(); else { if (this.k >= N) this.k = 0; else if (this.k === E.tests.length) this.k = 0; App.timer = setInterval(() => { if (this.k >= N) App.stop(); else this.k++; this.set(E); }, 260); } this.set(E); } },
  draw(el, E, W, m) {
    const seq = this.seq = play(E, this.mode); if (this.k == null) this.k = E.tests.length;
    const H = m ? 270 : 370, C = this.C = curve(E, seq, W, H, m ? 46 : 52, true), n = seq.length, base = `L${n1(C.X(n))},${C.bot}Z`;
    const s = [0, .25, .5, .75, 1].map(q => { const y = C.Y(C.all * q); return `<line x1="${C.X(0)}" x2="${W}" y1="${n1(y)}" y2="${n1(y)}" class="ln"/>${T(C.X(0) - 8, y + 5, q * 100 + "%", "end t2 s14")}`; }).join("") +
      `<path d="${C.d}${base}" class="tint"/><path d="${C.d}" class="uL" stroke-width="3"/><path d="${C.g}" class="mL"/>` +
      seq.map((q, i) => `<circle cx="${n1((C.X(i) + C.X(i + 1)) / 2)}" cy="${n1(C.Y(q.sum))}" r="${m ? 3 : 5}" class="${q.add.length ? "fu" : "fg"}" ${dt(E, q.i)}/>`).join("") +
      T(C.X(0), H - 8, "첫 테스트", "t2 s14") + T(C.X(n), H - 8, `테스트 ${n}개`, "end t2 s14") + T(W, H - 8, "빠진 값 추가", "end t2 s14") + `<g id="cur"></g>`;
    const F = known(E), sq = m ? 24 : 28, per = Math.floor(W / sq); let i = 0; const cells = F.flatMap(f => f.dom).map(v => { const x = (i % per) * sq + 2, y = Math.floor(i++ / per) * sq + 2; return `<rect x="${x}" y="${y}" width="${sq - 5}" height="${sq - 5}" rx="5" class="fg" id="q${E.i}-${v.f.id}-${v.id}" ${dv(v)}/>`; }).join("");
    el.innerHTML = `<div class="cap" id="cap"></div>${svg(W, H, s, "채움 곡선")}<input type="range" id="fill-at" min="0" max="${n + C.gap.length}" value="${this.k}" aria-label="테스트 몇 개까지 볼지"><div class="tools" style="margin:0 0 20px"><button class="btn main" data-do="play:1" id="pl">처음부터 보기</button></div>
<h2 style="margin-bottom:10px">가능한 값 ${C.all}개</h2>${svg(W, Math.ceil(C.all / per) * sq + 2, cells, "값 칸")}`;
    $("#fill-at").oninput = e => { App.stop(); this.k = +e.target.value; this.set(E); }; this.set(E);
  },
  set(E) { const {seq, C, k} = this, n = seq.length, q = seq[k - 1], g = Math.max(0, k - n), got = (k ? seq[Math.min(k, n) - 1].sum : 0) + g, lit = new Set(seq.slice(0, k).flatMap(q => q.add)), ext = new Set(C.gap.slice(0, g));
    $("#cur").innerHTML = `<line x1="${n1(C.X(k))}" x2="${n1(C.X(k))}" y1="${C.top - 8}" y2="${C.bot}" class="kL" style="stroke-width:2px"/><circle cx="${n1(C.X(k))}" cy="${n1(C.Y(got))}" r="8" class="${g ? "fw" : "fu"}" style="pointer-events:none"/>`;
    vals(E).forEach(v => { const r = $(`#q${E.i}-${v.f.id}-${v.id}`), c = lit.has(v) ? "fu" : ext.has(v) ? "f" + st(v) : k >= n && st(v) !== "u" ? "f" + st(v) : "fg"; if (r.getAttribute("class") !== c) r.setAttribute("class", c); });
    $("#cap").innerHTML = `<span class="big">${got} / ${C.all}</span><p>${!k ? "아직 테스트가 없습니다." : g ? `빠진 값 ${g}개를 더했습니다. 방금 더한 값: ${esc(C.gap[g - 1].f.s + " = " + C.gap[g - 1].label)}` : `${k}번째 ${esc(E.tests[q.i].n)}<br>${q.add.length ? `새 값 ${q.add.length}개${q.add.length < 4 ? ": " + esc(q.add.map(v => v.f.s + " = " + v.label).join(", ")) : ""}` : "새로 더한 값 없음"}`}</p>`;
    const r = $("#fill-at"); if (+r.value !== k) r.value = k; $("#pl").textContent = App.timer ? "멈춤" : "처음부터 보기"; },
  thumb() { const E = FD[0], C = curve(E, play(E, "file"), 300, 170, 14, false); return `<path d="${C.d}L${n1(C.X(45))},${C.bot}Z" class="tint"/><path d="${C.d}" class="uL" stroke-width="3"/><path d="${C.g}" class="mL"/>`; }
});

/* ---------- 9. mirror: the same value seen from both APIs ---------- */
const SAME = ["headers", "useYn", "keyType", "partnerStatus"];
const LINK = [["0|amount|negative", "1|orderAmount|negative", "생성 API가 음수 금액을 저장하므로 조회할 때도 만날 수 있는 값입니다."], ["0|partnerId|other_partner", "1|orderId|other_partner", "두 API 모두 인증한 제휴사와 요청한 제휴사가 같은지 확인하지 않습니다."]];
const both = () => SAME.flatMap(id => FD[0].f[id].dom.map(v => [v, FD[1].f[id].v[v.id]]));
App.add({
  id: "mirror", name: "API 거울", best: "한쪽 API에는 있는데 다른 쪽에만 없는 값이 보입니다.", both: true, only: "all",
  head() { const l = both(), one = l.filter(([a, b]) => (st(a) === "u") !== (st(b) === "u")).length, no = l.filter(([a, b]) => st(a) !== "u" && st(b) !== "u").length;
    return [`같은 인증 값 ${l.length}개 중 ${one}개는 한쪽 API에서만 시험했습니다`, `두 API가 같은 인증 코드를 거치므로 가운데 값이 같습니다. 왼쪽이 주문 생성, 오른쪽이 주문 조회입니다. 양쪽 모두 빠진 값은 ${no}개입니다.`]; },
  tools() { return seg("only", [["all", "모두"], ["diff", "한쪽만 빠짐"], ["no", "둘 다 빠짐"]], this.only); },
  on(a, b) { this.only = b; App.repaint(); },
  draw(el, E, W, m) {
    const mw = m ? 168 : 330, sw = (W - mw) / 2, rh = 46; let y = 40, s = T(sw / 2, 22, "주문 생성", "mid b s17") + T(W - sw / 2, 22, "주문 조회", "mid b s17");
    const box = (v, x) => `<g ${dv(v)}><rect x="${n1(x + 3)}" y="${y + 4}" width="${n1(sw - 6)}" height="${rh - 8}" rx="9" class="f${st(v)} a" style="--i:${Math.round(y / 12)}"/>${T(x + sw / 2, y + rh / 2 + 5.5, v.t.length ? (m ? v.t.length + "개" : `테스트 ${v.t.length}개`) : "빠짐", "mid b " + (st(v) === "u" ? "white" : ""))}</g>`;
    SAME.forEach(id => { const l = both().filter(([a]) => a.f.id === id).filter(([a, b]) => { const x = st(a) === "u", z = st(b) === "u"; return this.only === "all" || (this.only === "diff" ? x !== z : !x && !z); }); if (!l.length) return;
      s += T(W / 2, y + 24, FD[0].f[id].label, "mid t2 b"); y += 34;
      l.forEach(([a, b]) => { const d = (st(a) === "u") !== (st(b) === "u"); s += box(a, 0) + box(b, W - sw) + (d ? `<rect x="${n1(sw + 2)}" y="${y + 4}" width="${n1(mw - 4)}" height="${rh - 8}" rx="9" class="card"/>` : "") + T(W / 2, y + rh / 2 + 5.5, fit(a.label.replace(/ \(예.*/, ""), mw - 10, 16), "mid s16" + (d ? " b" : "")); y += rh; }); y += 12; });
    const bars = E => known(E).filter(f => !SAME.includes(f.id)).map(f => { const c = cnt(f.dom), w = m ? W : W / 2 - 20, k = w / f.dom.length; return `<div style="margin-top:14px"><b>${esc(f.label)}</b> <span style="color:var(--mute)">${c.u}/${c.n}</span>${svg(w, 30, f.dom.map((v, i) => `<rect x="${n1(i * k + 1.5)}" y="2" width="${n1(Math.min(k, 60) - 3)}" height="24" rx="6" class="f${st(v)}" ${dv(v)}/>`.replace(/x="[\d.]+"/, `x="${n1(i * Math.min(k, 60) + 1.5)}"`)).join(""), f.label)}</div>`; }).join("");
    el.innerHTML = svg(W, y, s, "두 API 비교") + `<h2 style="margin-top:26px">두 API를 이어 보면</h2>${LINK.map(([a, b, t]) => `<div class="cap" style="margin:12px 0 0"><p style="color:var(--ink);margin:0">${[a, b].map(k => { const v = byKey(k); return `<button class="btn" data-v="${esc(k)}" style="height:auto;padding:8px 14px;text-align:left"><i class="dot ${st(v)}" style="display:inline-block;vertical-align:-3px;margin-right:8px"></i>${esc(v.E.name.slice(3))} ${esc(v.f.s)}: ${esc(v.label)}</button>`; }).join(" → ")}</p><p>${t}</p></div>`).join("")}
<h2 style="margin-top:34px">각 API에만 있는 팩터</h2><div style="display:grid;gap:10px 40px;grid-template-columns:repeat(${m ? 1 : 2},minmax(0,1fr))">${FD.map(E => `<div><h3 style="margin-top:14px;color:var(--mute)">${E.name}</h3>${bars(E)}</div>`).join("")}</div>`;
  },
  thumb() { return both().filter((_, i) => [0, 1, 2, 4, 5, 9, 14, 15].includes(i)).map(([a, b], i) => `<rect x="24" y="${10 + i * 19}" width="84" height="14" rx="4" class="f${st(a)}"/><rect x="192" y="${10 + i * 19}" width="84" height="14" rx="4" class="f${st(b)}"/><rect x="${150 - [22, 30, 26, 18, 28, 20, 24, 16][i]}" y="${14 + i * 19}" width="${[44, 60, 52, 36, 56, 40, 48, 32][i]}" height="6" rx="3" class="fg"/>`).join(""); }
});

/* ---------- 10. sort: every missing value as a card that moves between boxes ---------- */
App.add({
  id: "sort", name: "분류함", best: "빠진 값 중 무엇부터 추가할지 정할 때 씁니다.", both: true, by: "c",
  head() { return [`빠진 값 ${TOT.miss}개 중 ${TOT.w}개부터 추가하면 됩니다`, "12월 23일에 빠진 값을 모두 실제로 돌려 본 결과로 나눴습니다. 나누는 기준을 바꾸면 카드가 자리를 옮깁니다. 카드를 누르면 돌려 본 결과가 나옵니다."]; },
  tools() { return seg("by", [["c", "돌려 본 결과"], ["f", "팩터"], ["e", "API"]], this.by); },
  on(a, b) { this.by = b; App.stop(); $$('[data-do^="by:"]').forEach(x => x.setAttribute("aria-pressed", x.dataset.do === "by:" + b)); this.lay(); },
  draw(el, E, W) {
    this.l = ALL.filter(v => st(v) !== "u"); this.W = W;
    el.innerHTML = `<div id="box" style="position:relative;transition:height .7s"><div id="gh"></div>${this.l.map((v, i) => `<button class="pill ${st(v)}" id="p${i}" data-v="${esc(v.key)}"><small>${v.E.name.slice(3)}</small><span><b>${esc(v.f.s)}</b> ${esc(v.label)}</span></button>`).join("")}</div>`; this.lay();
  },
  lay() {
    const W = this.W, key = {c: v => v.c, f: v => v.f.s, e: v => v.E.i}[this.by], ks = this.by === "c" ? VO : [...new Set(this.l.map(key))], cols = W >= 700 ? 2 : 1, cw = (W - (cols - 1) * 36) / cols, H = Array(cols).fill(0); let gh = "";
    ks.forEach(k => { const c = H.indexOf(Math.min(...H)), x = c * (cw + 36), l = this.l.filter(v => key(v) === k), hh = this.by === "c" ? 76 : 40; let y = H[c], px = 0;
      gh += `<div class="gh" style="left:${n1(x)}px;top:${y}px;width:${n1(cw)}px">${esc(this.by === "c" ? VD[k][0] : this.by === "e" ? FD[k].name : k)} ${l.length}개${this.by === "c" ? `<p>${VD[k][1]}</p>` : ""}</div>`; y += hh;
      l.forEach(v => { const w = Math.min(cw, tw(v.f.s + " " + v.label, 16) * 1.06 + 74); if (px && px + w > cw) { px = 0; y += 50; } const p = $("#p" + this.l.indexOf(v)); p.style.cssText = `left:${n1(x + px)}px;top:${y}px;width:${n1(w)}px`; px += w + 8; }); H[c] = y + 78; });
    $("#gh").innerHTML = gh; $("#box").style.height = Math.max(...H) + "px";
  },
  thumb() { let s = ""; VO.forEach((k, i) => { const n = ALL.filter(v => v.c === k).length, x = 18 + (i % 2) * 138, y = 12 + (i >> 1) * 78; s += `<rect x="${x}" y="${y}" width="126" height="68" rx="9" class="bgf"/>`; for (let j = 0; j < n; j++) s += `<rect x="${x + 9 + (j % 4) * 28}" y="${y + 9 + Math.floor(j / 4) * 18}" width="24" height="12" rx="6" class="f${i < 2 ? "w" : "m"}"/>`; }); return s; }
});
}
