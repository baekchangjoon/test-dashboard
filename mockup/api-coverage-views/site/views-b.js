// 5 넓이 지도, 6 주소 나무, 7 업무 × 동작 표, 8 줄 세우기
{
/* ---------- 5. 넓이 지도: 넓이는 응답 갈래 수, 색은 커버리지 ---------- */
const squarify = (l, x, y, w, h) => { const out = [], tot = l.reduce((s, q) => s + q.v, 0); if (!tot) return out; const k = w * h / tot; let r = [...l].sort((a, b) => b.v - a.v);
  while (r.length) { const side = Math.min(w, h), bad = t => { const s = t.reduce((a, q) => a + q.v * k, 0), z = s / side; return Math.max(...t.map(q => Math.max(q.v * k / z / z, z * z / (q.v * k)))); }; let t = [r[0]], i = 1; while (i < r.length && bad([...t, r[i]]) <= bad(t)) t.push(r[i++]);
    const s = t.reduce((a, q) => a + q.v * k, 0), z = s / side; let o = 0; t.forEach(q => { const d = q.v * k / z; out.push(w >= h ? {q, x, y: y + o, w: z, h: d} : {q, x: x + o, y, w: d, h: z}); o += d; }); if (w >= h) { x += z; w -= z; } else { y += z; h -= z; } r = r.slice(i); }
  return out; };
const BC = {n: "fn", x: "fx", 1: "q1", 2: "q2", 3: "q3", 4: "q5"};
App.add({
  id: "area", name: "넓이 지도", best: "응답이 많은 큰 API가 얼마나 비었는지 드러납니다.", by: "n", key: false,
  reset() { this.by = "n"; },
  head(D) { const a = [...D.apis].filter(a => a.st !== "x").sort((a, b) => (b.n - b.h) - (a.n - a.h))[0]; return [`가장 크게 빈 API는 ${a.s}입니다`, `칸의 넓이가 코드에 적힌 응답 수이고, 색이 진할수록 커버리지가 높습니다. ${a.s}에는 응답이 ${a.n}가지 있는데 ${a.h ? a.h + "가지만 확인했습니다" : "하나도 확인하지 못했습니다"}.`]; },
  tools(D) { return seg("by", [["n", "응답 수만큼"], ["1", "모두 같은 넓이"]], this.by) + `<p class="ramp"><span><i class="n"></i>없음</span><span><i class="b1"></i>1~39%</span><span><i class="b2"></i>40~69%</span><span><i class="b3"></i>70~99%</span><span><i class="b4"></i>100%</span>${D.c.unk ? `<span><i class="x"></i>측정 안 됨</span>` : ""}</p>`; },
  on(a, b) { this.by = b; App.repaint(); },
  draw(el, D, W, m) { const val = a => this.by === "n" ? a.n : 1, H = m ? (D.fake ? 1900 : 900) : (D.fake ? W * .82 : W * .56); let i = 0;
    const s = squarify(D.doms.map((d, k) => ({d, k, v: d.l.reduce((s, a) => s + val(a), 0)})), 0, 0, W, H).map(g => { const x = g.x + 3, y = g.y + 3, w = g.w - 6, h = g.h - 6, d = g.q.d;
      return `<g ${doo("dom:" + g.q.k, d.d + " 목록")}><rect x="${n1(x)}" y="${n1(y)}" width="${n1(w)}" height="28" class="hit"/>${T(x + 4, y + 20, fit(d.d, w - 60, 17), "b s17")}${T(x + w - 4, y + 20, (d.c.pct ?? "?") + "%", "end t2 s16")}</g>` + squarify(d.l.map(a => ({a, v: val(a)})), x, y + 30, w, h - 30).map(c => { const a = c.q.a, b = band(a.p01), cw = c.w - 3, ch = c.h - 3, z = cw > 130 && ch > 60 ? 16 : 14, wh = b === 4 ? "white" : "", nm = fit(a.s, cw - 14, z);
        return `<g ${da(a)}><rect x="${n1(c.x + 1.5)}" y="${n1(c.y + 1.5)}" width="${n1(cw)}" height="${n1(ch)}" rx="7" class="cell ${BC[b]} a" style="--i:${i++}"/>${ch > 27 && nm.replace("…", "").length > 1 ? T(c.x + 9, c.y + 22, nm, `s${z} ${wh}`) : ""}${ch > 48 && cw > 38 ? T(c.x + 9, c.y + 43, a.st === "x" ? "?" : ptxt(a), `b s${z} ${wh}`) : ""}</g>`; }).join(""); }).join("");
    el.innerHTML = svg(W, H, s, "응답 수로 나눈 넓이 지도"); },
  thumb(D) { return squarify(D.apis.map(a => ({a, v: a.n})), 12, 12, 276, 146).map(c => `<rect x="${n1(c.x + 1)}" y="${n1(c.y + 1)}" width="${n1(c.w - 2)}" height="${n1(c.h - 2)}" rx="3" class="${BC[band(c.q.a.p01)]}"/>`).join(""); }
});

/* ---------- 6. 주소 나무: URL이 가지를 치고, 가지 끝에 메서드가 달린다 ---------- */
const build = D => { const root = {k: "/api", label: "/api", kids: [], apis: [], dep: 0}; let id = 0; root.id = id++;
  const kid = (p, k, label) => p.kids.find(q => q.k === k) || (p.kids.push({k, label, kids: [], apis: [], dep: p.dep + 1, id: id++, up: p}), p.kids.at(-1));
  D.doms.forEach((d, i) => d.l.forEach(a => { let n = root; if (D.fake) { n = kid(root, "#" + d.d, d.d); n.dom = 1; } a.p.split("/").slice(2).forEach(s => n = kid(n, s, "/" + s)); n.apis.push(a); }));
  const all = n => n.all = [...n.apis, ...n.kids.flatMap(all)]; all(root); return root; };
App.add({
  id: "tree", name: "주소 나무", best: "주소 구조를 아는 사람이 빈 주소를 바로 짚습니다.", shut: null,
  reset(D) { this.t = build(D); this.shut = new Set(); if (D.fake) { const l = [...this.t.kids].sort((a, b) => sum(a.all).pct - sum(b.all).pct); l.slice(1).forEach(n => this.shut.add(n.id)); } },
  head(D) { const l = D.apis.filter(a => a.st === "n"); return [l.length === 1 ? `테스트가 닿지 않은 주소는 ${l[0].m} ${l[0].p} 하나입니다` : `테스트가 닿지 않은 주소가 ${l.length}개 있습니다`, "주소가 /api에서 갈라져 나갑니다. 가지 굵기가 그 아래 API 수이고, 끝에 달린 칸이 메서드별 커버리지입니다. 가지 이름을 누르면 접히고 펼쳐집니다."]; },
  tools() { return `<button class="btn" data-do="all:0">모두 펼치기</button><button class="btn" data-do="all:1">모두 접기</button>`; },
  on(a, b) { if (a === "fold") this.shut.has(+b) ? this.shut.delete(+b) : this.shut.add(+b); else { this.shut.clear(); if (+b) this.t.kids.forEach(n => n.kids.length && this.shut.add(n.id)); } App.repaint(true); },
  draw(el, D, W, m) { const step = m ? 20 : 74, bw = m ? 102 : 118, bh = 38; let y = 0, br = "", s = "", i = 0; const x0 = 8;
    const go = n => { const x = x0 + n.dep * step, shut = this.shut.has(n.id) || (n.dep === 0 && false), c = sum(n.all), lw = tw(n.label, 17) * 1.08, fold = n.kids.length > 0 && n.dep > 0; let bx = x + 14 + lw + (fold ? 30 : 12), by = y; n.y = y + 24; n.x = x;
      const list = shut ? [] : n.apis; if (list.length && bx + bw * Math.min(list.length, m ? 2 : 1) > W) { bx = x + 14; by = y + 42; } const sx = bx;
      const roll = shut || n.dep === 0 || (D.fake && n.dep === 1) ? `${c.known ? c.known + "개 중 " + c.hit + "개" : c.all + "개"} · ${c.pct ?? "?"}%` : "";
      if (n.up) { const u = n.up, w = Math.min(13, 1.8 + Math.sqrt(n.all.length) * 1.7); br += `<path d="M${n1(u.x + 5)},${n1(u.y + 8)}V${n1(n.y - 14)}Q${n1(u.x + 5)},${n1(n.y)} ${n1(u.x + 5 + Math.min(14, step * .6))},${n1(n.y)}H${n1(x + 6)}" class="${c.known && !c.hit ? "mL" : c.known ? "bL" : "xL"}" stroke-width="${n1(w)}"/>`; }
      s += `<g ${fold ? doo("fold:" + n.id, n.label + (shut ? " 펼치기" : " 접기")) : ""}><rect x="${n1(x + 8)}" y="${y + 4}" width="${n1(lw + (fold ? 26 : 10))}" height="40" rx="9" class="${n.dom || n.dep === 0 ? "card" : "bgf"}"/>${T(x + 14, y + 30, n.label, "b s17")}${fold ? T(x + 18 + lw, y + 30, shut ? "+" : "−", "b s17 t2") : ""}</g>`;
      if (roll) s += T(x + 14 + lw + (fold ? 28 : 14), y + 30, fit(roll, W - (x + 14 + lw + 28), 15), "t2 s15");
      list.forEach(a => { if (bx + bw > W + 6) { bx = sx; by += 46; } const w = bw - 8; s += `<g ${da(a)} ><g class="a" style="--i:${i++}"><rect x="${n1(bx)}" y="${by + 5}" width="${w}" height="${bh}" rx="9" class="${a.st === "n" ? "fn" : a.st === "x" ? "fx" : "pt"}"/>${a.h ? `<rect x="${n1(bx)}" y="${by + 5}" width="${n1(Math.max(12, w * a.p01))}" height="${bh}" rx="9" class="q2"/>` : ""}</g>${T(bx + 8, by + 30, a.m === "DELETE" ? "DEL" : a.m, "b s14")}${T(bx + w - 7, by + 30, ptxt(a), "end s14")}</g>`; bx += bw; });
      if (!m && list.length && by === y) { const t = list.map(a => a.s).join(" · "); if (bx + tw(t, 15) + 14 < W) s += T(bx + 6, by + 30, t, "t2 s15"); }
      y = by + 52; if (!shut) n.kids.forEach(go); };
    go(this.t); el.innerHTML = svg(W, y, br + s, "주소 나무"); },
  thumb(D) { const t = build(DATA[0]); let y = 24, s = ""; t.kids.slice(1).forEach((n, i) => { const yy = 26 + i * 38; s += `<path d="M24,20V${yy - 8}Q24,${yy} 34,${yy}H70" class="bL" stroke-width="5"/>`; n.all.slice(0, 5).forEach((a, k) => s += `<rect x="${76 + k * 42}" y="${yy - 12}" width="36" height="24" rx="5" class="${a.st === "n" ? "fn" : "pt"}"/>${a.h ? `<rect x="${76 + k * 42}" y="${yy - 12}" width="${n1(36 * a.p01)}" height="24" rx="5" class="q3"/>` : ""}`); }); return s; }
});

/* ---------- 7. 업무 × 동작 표 ---------- */
const VERB = [["GET", "조회"], ["POST", "등록·실행"], ["PUT", "수정"], ["DELETE", "삭제"]];
App.add({
  id: "verb", name: "동작 표", best: "조회만 확인하고 수정·삭제는 비워 둔 버릇이 보입니다.",
  head(D) { const v = VERB.map(([m, l]) => [l, sum(D.apis.filter(a => a.m === m))]).filter(x => x[1].known).sort((a, b) => b[1].pct - a[1].pct); return [`${jo(v[0][0], "은", "는")} ${v[0][1].pct}%, ${jo(v.at(-1)[0], "은", "는")} ${v.at(-1)[1].pct}% 확인했습니다`, "가로줄이 업무, 세로줄이 동작입니다. 고리 하나가 API이고 큰 숫자는 그 칸의 커버리지입니다. 칸이나 제목을 누르면 목록이 나옵니다."]; },
  on(a, b, D) { const [d, v] = b.split(":"); App.list((d === "*" ? "" : D.doms[d].d + " ") + VERB[v][1], (d === "*" ? D.apis : D.doms[d].l).filter(a => a.m === VERB[v][0])); },
  draw(el, D, W, m) { const lx = m ? 0 : 150, cw = (W - lx) / 4, r = m ? 11 : 13, pitch = r * 2 + 5, per = Math.max(1, Math.floor((cw - 16) / pitch)); let s = "", y = 62, i = 0;
    VERB.forEach(([v, l], k) => { const c = sum(D.apis.filter(a => a.m === v)), x = lx + cw * k; s += `<g ${doo(`cell:*:${k}`, l + " 목록")}><rect x="${n1(x + 2)}" y="0" width="${n1(cw - 4)}" height="56" rx="10" class="card"/>${T(x + cw / 2, 24, l, "mid b s16")}${T(x + cw / 2, 45, `${c.pct ?? "-"}%`, "mid t2")}</g>`; });
    D.doms.forEach((d, j) => { const cells = VERB.map(([v]) => d.l.filter(a => a.m === v)), h = 44 + Math.max(...cells.map(l => Math.ceil(l.length / per))) * pitch + 8; if (m) y += 34;
      s += `<g ${doo("dom:" + j, d.d + " 목록")}><rect x="0" y="${m ? y - 30 : y}" width="${m ? W : lx - 8}" height="${m ? 28 : 40}" class="hit"/>${T(2, m ? y - 9 : y + 28, d.d, "b s17")}${m ? T(W - 2, y - 9, (d.c.pct ?? "?") + "%", "end t2 s16") : T(2, y + 50, `${d.c.pct ?? "?"}%`, "t2 s16")}</g>`;
      cells.forEach((l, k) => { const x = lx + cw * k; if (!l.length) { s += `<rect x="${n1(x + 2)}" y="${y + 2}" width="${n1(cw - 4)}" height="${h - 4}" rx="10" class="ln"/>` + T(x + cw / 2, y + h / 2 + 5, "없는 동작", "mid t2 s14"); return; } const c = sum(l), cls = c.pct === null ? "fx" : c.pct === 0 ? "miss0" : c.pct < 40 ? "q0" : c.pct < 70 ? "q1" : "q2";
        s += `<g ${doo(`cell:${j}:${k}`, `${d.d} ${VERB[k][1]} 목록`)}><rect x="${n1(x + 2)}" y="${y + 2}" width="${n1(cw - 4)}" height="${h - 4}" rx="10" class="${cls}"/>${T(x + 12, y + 29, c.pct === null ? "?" : c.pct + "%", "b s17")}</g>` + l.map((a, q) => mark(a, x + 10 + r + q % per * pitch, y + 42 + r + Math.floor(q / per) * pitch, r, i++)).join(""); }); y += h + 4; });
    el.innerHTML = svg(W, y, s, "업무와 동작별 커버리지"); },
  thumb(D) { return D.doms.slice(0, 4).map((d, j) => VERB.map(([v], k) => { const l = d.l.filter(a => a.m === v), c = sum(l), x = 24 + k * 64, y = 14 + j * 37; return `<rect x="${x}" y="${y}" width="58" height="32" rx="6" class="${!l.length ? "bgf" : c.pct === 0 ? "miss0" : c.pct < 40 ? "q1" : c.pct < 70 ? "q2" : "q3"}"/>`; }).join("")).join(""); }
});

/* ---------- 8. 줄 세우기: 커버리지 구간마다 API를 쌓는다 ---------- */
const BK = [["없음", 0, 0], ["1~19%", .001, .2], ["20~39%", .2, .4], ["40~59%", .4, .6], ["60~79%", .6, .8], ["80~99%", .8, 1], ["100%", 1, 9]];
const bk = a => a.st === "x" ? 7 : !a.h ? 0 : a.p01 >= 1 ? 6 : BK.findIndex((b, i) => i && a.p01 >= b[1] - 1e-9 && a.p01 < b[2] - 1e-9);
App.add({
  id: "dist", name: "줄 세우기", best: "목표 커버리지를 정하고 몇 개가 못 미치는지 셉니다.", goal: 60, dom: "",
  reset() { this.goal = 60; this.dom = ""; },
  head(D) { const l = D.apis.filter(a => a.st !== "x"), k = l.filter(a => a.p01 >= .6 - 1e-9).length; return [`커버리지 60%를 넘긴 API는 ${l.length}개 중 ${k}개입니다`, "커버리지가 비슷한 API끼리 모아 쌓았습니다. 아래 막대로 목표를 바꾸면 목표를 채운 API와 못 미친 API를 다시 셉니다."]; },
  tools(D) { return `<label class="fld">업무 <select data-in="dom" id="dom"><option value="">전체</option>${D.doms.map((d, i) => `<option value="${i}" ${this.dom === String(i) ? "selected" : ""}>${esc(d.d)}</option>`).join("")}</select></label><label class="fld wide">목표 커버리지 <b id="gv">${this.goal}%</b><input type="range" id="goal" data-in="goal" min="20" max="100" step="20" value="${this.goal}"></label>`; },
  input(k, v) { if (k === "goal") this.goal = +v; else this.dom = v; if (k === "goal") $("#gv").textContent = v + "%"; const st = $("#stage"); st.classList.add("still"); this.draw(st, App.D, App.w, App.w < 640); },
  draw(el, D, W, m) { const B = [...BK.map(b => b[0]), ...(D.c.unk ? ["측정 안 됨"] : [])], g = this.goal / 20 + 1, L = B.map((_, i) => D.apis.filter(a => bk(a) === i).sort((a, b) => a.p01 - b.p01)), dim = a => this.dom !== "" && D.doms[this.dom].d !== a.d; let s = "", H, k = 0;
    const pool = D.apis.filter(a => a.st !== "x" && !dim(a)), yes = pool.filter(a => a.p01 >= this.goal / 100 - 1e-9).length;
    const box = (a, x, y, w) => `<g ${da(a)} class="${dim(a) ? "dim" : ""}"><rect x="${n1(x)}" y="${n1(y)}" width="${n1(w)}" height="40" rx="9" class="bgf edge"/>${ring(a, x + 17, y + 20, 10, k++)}${T(x + 32, y + 26, fit(a.s, w - 36, 15), "s15")}</g>`;
    const dot = (a, x, y) => `<g class="${dim(a) ? "dim" : ""}">${mark(a, x, y, 12, k++)}</g>`;
    if (!m) { const cw = W / B.length, per = Math.max(1, Math.floor((cw - 14) / 31)), rows = D.fake ? Math.max(...L.map(l => Math.ceil(l.length / per))) * 31 : Math.max(...L.map(l => l.length)) * 45, base = rows + 40;
      B.forEach((t, i) => { const x = cw * i, on = i >= g && i < 7; s += `<rect x="${n1(x + 3)}" y="0" width="${n1(cw - 6)}" height="${base + 4}" rx="10" class="${on ? "tint0" : "card"}"/>` + L[i].map((a, q) => D.fake ? dot(a, x + (cw - per * 31) / 2 + 15.5 + q % per * 31, base - 16 - Math.floor(q / per) * 31) : box(a, x + 8, base - 45 - q * 45, cw - 16)).join("") + T(x + cw / 2, base + 28, t, "mid b s16") + T(x + cw / 2, base + 50, L[i].length + "개", "mid t2"); });
      const gx = cw * g; s += `<path d="M${n1(gx)},0V${base + 4}" class="kL"/>` + T(gx + 12, 24, `목표 ${this.goal}%부터`, "b s16"); if (gx + 130 > W) s = s.replace(T(gx + 12, 24, `목표 ${this.goal}%부터`, "b s16"), T(gx - 12, 24, `목표 ${this.goal}%`, "end b s16")); H = base + 60;
    } else { const lx = 84, w = W - lx - 8, per = Math.floor(w / 31); let y = 0; B.forEach((t, i) => { if (i === g) { s += `<path d="M0,${y + 2}H${W}" class="kL"/>` + T(0, y + 26, `목표 ${this.goal}%부터`, "b s16"); y += 38; } const h = Math.max(44, D.fake ? Math.ceil(L[i].length / per) * 31 + 12 : L[i].length * 45 + 6), on = i >= g && i < 7; s += `<rect x="${lx - 6}" y="${y}" width="${W - lx + 6}" height="${h}" rx="10" class="${on ? "tint0" : "card"}"/>` + T(0, y + 27, t, "b s15") + (L[i].length ? "" : T(lx + 6, y + 27, "없음", "t2")) + L[i].map((a, q) => D.fake ? dot(a, lx + 14 + q % per * 31, y + 21 + Math.floor(q / per) * 31) : box(a, lx, y + 4 + q * 45, w)).join(""); y += h + 6; }); H = y; }
    el.innerHTML = `<div class="tri"><p><b>${yes}</b>목표를 채움</p><p><b>${pool.length - yes}</b>목표에 못 미침</p>${D.c.unk ? `<p><b>${D.apis.filter(a => a.st === "x" && !dim(a)).length}</b>측정 안 됨</p>` : ""}</div>` + svg(W, H, s, "커버리지 구간별 API"); },
  thumb(D) { const n = [0, 0, 0, 0, 0, 0, 0]; let s = ""; D.apis.forEach(a => { const b = bk(a); if (b > 6) return; const q = n[b]++, z = D.fake ? 9 : 17; if (q * z < 130) s += `<rect x="${22 + b * 37}" y="${n1(150 - (q + 1) * z)}" width="32" height="${z - 2}" rx="3" class="${b ? "q" + Math.min(5, 1 + Math.ceil(b * .67)) : "fn"}"/>`; }); return s + `<path d="M14,152H288" class="ln"/><path d="M166,14V152" class="kL"/>`; }
});
}
