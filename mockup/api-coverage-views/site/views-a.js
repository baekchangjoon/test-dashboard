// 1 타일 벽, 2 노선도, 3 관문, 4 꽃잎
{
/* ---------- 1. 타일 벽: API 하나가 타일 하나, 물이 찬 높이가 커버리지 ---------- */
App.add({
  id: "wall", name: "타일 벽", best: "전체 API를 한눈에 훑고 빈 타일을 바로 찾습니다.", f: "all",
  reset() { this.f = "all"; },
  head(D) { const c = D.c; return [`${RATE(D)}`, `타일 하나가 API 하나입니다. 파란 높이가 커버리지이고, 주황 테두리는 테스트가 없는 API입니다. ${c.full}개는 끝까지 찼고 ${c.part}개는 덜 찼습니다.`]; },
  tools(D) { const c = D.c; return seg("f", [["all", "전체"], ["n", `테스트 없음 ${c.none}`], ["p", `일부 ${c.part}`], ["f", `모두 ${c.full}`], ...(c.unk ? [["x", `측정 안 됨 ${c.unk}`]] : [])], this.f); },
  on(a, b) { this.f = b; App.repaint(true); },
  draw(el, D) { let i = 0;
    el.innerHTML = `<div class="wall ${D.fake ? "many" : ""}">${D.doms.map((d, k) => `<section><h3><button class="lnk" data-do="dom:${k}">${esc(d.d)}</button><span>${d.c.pct ?? "?"}%</span></h3><div class="tiles">${d.l.map(a =>
      `<button class="tile ${a.st}${this.f !== "all" && this.f !== a.st ? " dim" : ""}" ${da(a)} style="--p:${a.st === "x" ? 0 : a.pct}%;--i:${i++}"><span class="nm">${esc(a.s)}</span><b>${ptxt(a)}</b></button>`).join("")}</div></section>`).join("")}</div>`; },
  thumb(D) { return D.apis.slice(0, 40).map((a, i) => { const n = D.apis.length > 20 ? 10 : 6, w = 264 / n - 5, h = n > 6 ? w + 6 : w * .98, x = 20 + i % n * (w + 5), y = (n > 6 ? 16 : 16) + Math.floor(i / n) * (h + 5), q = a.p01 || 0;
    return `<rect x="${n1(x)}" y="${n1(y)}" width="${n1(w)}" height="${n1(h)}" rx="4" class="${a.st === "n" ? "fn" : a.st === "x" ? "fx" : "tint0"}"/>${q ? `<rect x="${n1(x)}" y="${n1(y + h * (1 - q))}" width="${n1(w)}" height="${n1(h * q)}" rx="4" class="q3"/>` : ""}`; }).join(""); }
});

/* ---------- 2. 노선도: 업무가 노선, API가 역 ---------- */
const snake = (l, W, per, y0, rh) => l.map((a, i) => { const r = Math.floor(i / per), c = i % per, cw = W / per; return {a, r, x: cw * ((r % 2 ? per - 1 - c : c) + .5), y: y0 + r * rh}; });
const track = (p, W, rh) => p.slice(1).map((q, i) => { const o = p[i], bad = o.a.st === "n" || q.a.st === "n", x = o.a.st === "x" || q.a.st === "x", c = bad ? "mL" : x ? "xL" : "uL";
  if (o.r === q.r) return `<path d="M${n1(o.x)},${n1(o.y)}H${n1(q.x)}" class="${c}" stroke-width="5"/>`;
  const e = o.x > W / 2 ? W - 6 : 6, k = 26; return `<path d="M${n1(o.x)},${n1(o.y)}H${n1(e + (o.x > W / 2 ? -k : k))}Q${n1(e)},${n1(o.y)} ${n1(e)},${n1(o.y + k)}V${n1(q.y - k)}Q${n1(e)},${n1(q.y)} ${n1(e + (o.x > W / 2 ? -k : k))},${n1(q.y)}H${n1(q.x)}" class="${c}" stroke-width="5"/>`; }).join("");
App.add({
  id: "line", name: "노선도", best: "업무마다 어디서 길이 끊기는지 따라가 봅니다.", i: 0,
  reset(D) { this.q = low(D.apis.filter(a => a.st !== "x")); this.i = this.q[0].i; },
  head(D) { const b = [...D.doms].filter(d => d.c.pct !== null).sort((a, b) => a.c.pct - b.c.pct)[0];
    return [`${b.d} 노선이 ${b.c.pct}%로 가장 많이 비었습니다`, "노선 하나가 업무, 역 하나가 API입니다. 역 고리의 파란 부분이 커버리지이고, 테스트가 없는 역 앞뒤는 점선으로 끊깁니다. 역을 누르면 열차가 그 역으로 갑니다."]; },
  tools() { return `<button class="btn main" data-do="next">다음 빈 역으로</button><button class="btn" data-do="prev">이전</button>`; },
  on(a, b, D) { const k = this.q.findIndex(x => x.i === this.i), n = this.q.length; this.i = this.q[(k + (a === "next" ? 1 : n - 1)) % n].i; this.sel(D, true); },
  onApi(a) { this.i = a.i; this.sel(App.D); App.openApi(a); },
  draw(el, D, W, m) {
    const per = m ? (D.fake ? 4 : 3) : Math.min(D.fake ? 10 : 6, Math.max(4, Math.floor(W / (D.fake ? 104 : 150)))), cw = W / per, rh = m ? 104 : 112, r = m ? 17 : 20; let y = 0, s = ""; this.P = {};
    D.doms.forEach((d, k) => { const p = snake(d.l, W, per, y + 74, rh), h = 74 + (p.at(-1).r + 1) * rh - 24;
      s += `<g ${doo("dom:" + k, d.d + " 목록")}><rect x="0" y="${y}" width="${W}" height="40" rx="10" class="card"/>${T(14, y + 26, d.d, "b s17")}${T(W - 14, y + 26, `${d.c.known}개 중 ${d.c.hit}개 · ${d.c.pct ?? "?"}%`, "end t2 s16")}</g>${track(p, W, rh)}` +
        p.map((q, i) => { this.P[q.a.i] = q; return `<g ${da(q.a)}><circle cx="${n1(q.x)}" cy="${n1(q.y)}" r="${r + 5}" class="bgf"/>${ring(q.a, q.x, q.y, r, i)}${T(q.x, q.y + r + 21, fit(q.a.s, cw - 8, 15), "mid s15")}${T(q.x, q.y + r + 40, q.a.st === "x" ? "측정 안 됨" : ptxt(q.a), "mid t2 s14")}</g>`; }).join(""); y += h + 22; });
    el.innerHTML = `<div class="cap" id="cap" aria-live="polite"></div>` + svg(W, y, s + `<g class="train" id="train"><circle r="${r + 7}" class="kL"/></g>`, "업무별 API 노선"); this.sel(D);
  },
  sel(D, go) { const a = D.apis[this.i], q = this.P[a.i], miss = a.o.filter(o => o.y === false).map(o => o.l); $("#train").setAttribute("style", `transform:translate(${n1(q.x)}px,${n1(q.y)}px)`);
    $("#cap").innerHTML = `<b>${esc(a.d)} · ${esc(a.s)} ${a.st === "x" ? "측정 안 됨" : ptxt(a) === "없음" ? "테스트 없음" : ptxt(a)}</b><p>${a.st === "x" ? "테스트 결과가 들어온 적이 없습니다." : miss.length ? `빈 응답 ${miss.length}가지: ${esc(miss.slice(0, 3).join(", "))}${miss.length > 3 ? " 등" : ""}` : "모든 응답을 확인했습니다."}</p>`;
    if (go) $(`#stage [data-a="${a.i}"]`).scrollIntoView({block: "center", behavior: matchMedia?.("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth"}); },
  thumb(D) { return D.doms.slice(-4).map((d, j) => { const l = d.l.slice(0, 5), y = 28 + j * 38; return l.slice(1).map((a, i) => `<path d="M${36 + i * 56},${y}h56" class="${a.st === "n" || l[i].st === "n" ? "mL" : "uL"}" stroke-width="4"/>`).join("") + l.map((a, i) => `<circle cx="${36 + i * 56}" cy="${y}" r="14" class="card"/>` + ring(a, 36 + i * 56, y, 12)).join(""); }).join(""); }
});

/* ---------- 3. 관문: 네 관문을 차례로 통과한 API만 남는다 ---------- */
const GT = [["전체", "측정한 API"], ["테스트가 부름", "요청을 보낸 테스트가 있음"], ["성공을 확인", "성공 응답을 하나 이상 확인"], ["오류도 확인", "거절·오류 응답을 하나 이상 확인"], ["모두 확인", "코드에 적힌 응답을 전부 확인"]];
const gates = D => { const pass = [a => a.st !== "x", a => a.h > 0, a => a.o.some(o => o.k === "ok" && o.y), a => a.o.some(o => o.k === "no" && o.y) || !a.o.some(o => o.k === "no"), a => a.h === a.n]; let l = D.apis.filter(pass[0]);
  return pass.map((f, i) => { const k = l.filter(f), out = l.filter(a => !f(a)); l = k; return {i, in: k, out}; }); };
const items = (l, x, y, w, names, k = 0) => { if (names) return {h: l.length * 40, s: l.map((a, i) => `<g ${da(a)}><rect x="${n1(x)}" y="${n1(y + i * 40)}" width="${n1(w)}" height="38" rx="10" class="hit"/>${ring(a, x + 14, y + i * 40 + 19, 11, k + i)}${T(x + 33, y + i * 40 + 25, fit(a.s, w - 36, 16), "s16")}</g>`).join("")};
  const n = Math.max(1, Math.floor(w / 31)); return {h: Math.ceil(l.length / n) * 31, s: l.map((a, i) => mark(a, x + 14 + i % n * 31, y + 14 + Math.floor(i / n) * 31, 12, k + i)).join("")}; };
App.add({
  id: "gate", name: "관문", best: "테스트가 어느 깊이에서 멈추는지 단계별로 셉니다.",
  head(D) { const g = gates(D); return [`${g[0].in.length}개 중 ${g[4].in.length}개만 끝까지 통과합니다`, "왼쪽에서 들어온 API가 관문 네 개를 차례로 지납니다. 띠의 두께가 남은 개수이고, 띠 아래에 적힌 것이 다음 관문에서 멈춘 API입니다."].map((s, i) => i && App.w < 860 ? s.replace("왼쪽", "위").replace("띠 아래에", "띠 옆에") : s); },
  draw(el, D, W) { const m = W < 860;
    const g = gates(D), N = g[0].in.length, names = !D.fake, unk = D.apis.filter(a => a.st === "x"); let s = "", H;
    if (!m) { const cw = W / 5, top = 78, M = 150, cy = top + M / 2, hh = q => Math.max(q ? 5 : 0, M * q.in.length / N);
      s += T(8, 24, GT[0][0], "b s17") + T(8, 46, GT[0][1], "t2");
      for (let i = 1; i < 5; i++) { const x0 = cw * (i - 1), x1 = cw * i, a = hh(g[i - 1]) / 2, b = hh(g[i]) / 2, bx = x1 - 34, by = cy + a;
        s += `<path d="M${n1(x0)},${n1(cy - a)}H${n1(x1 - 60)}C${n1(x1 - 25)},${n1(cy - a)} ${n1(x1 - 30)},${n1(cy - b)} ${n1(x1)},${n1(cy - b)}V${n1(cy + b)}C${n1(x1 - 30)},${n1(cy + b)} ${n1(x1 - 25)},${n1(cy + a)} ${n1(x1 - 60)},${n1(cy + a)}H${n1(x0)}Z" class="q${i}"/>`;
        s += `<path d="M${n1(x1)},${top - 14}V${n1(cy - b)}M${n1(x1)},${n1(cy + b)}V${top + M + 14}" class="kL"/>` + T(x1 + 12, 24, GT[i][0], "b s17") + T(x1 + 12, 46, GT[i][1].replace(" 응답을 ", " 응답 ").replace("거절·오류", "오류"), "t2 s14"); }
      const b = hh(g[4]) / 2; s += `<rect x="${n1(cw * 4)}" y="${n1(cy - b)}" width="${n1(cw)}" height="${n1(b * 2)}" class="q5"/>`;
      g.forEach((q, i) => { s += T(cw * i + 16, cy + 9, q.in.length + "개", `s26 ${i === 4 ? "white" : i > 2 ? "" : ""}`); });
      let y = top + M + 44, h = 0; for (let i = 1; i < 5; i++) { const x = cw * (i - 1) + 14, w = cw - 28, r = items(g[i].out, x, y + 16, w, names, i * 4); s += T(x, y, g[i].out.length ? `다음 관문에서 멈춤 ${g[i].out.length}개` : "모두 다음으로 감", "b s16") + r.s; h = Math.max(h, r.h); }
      const r = items(g[4].in, cw * 4 + 14, y + 16, cw - 14, names, 20); s += T(cw * 4 + 14, y, `통과 ${g[4].in.length}개`, "b s16") + r.s; H = y + 30 + Math.max(h, r.h);
    } else { const bw = 92, cx = bw / 2; let y = 0; const ww = q => Math.max(5, bw * q.in.length / N), x = bw + 20, w = W - x;
      s += T(x, 20, GT[0][0], "b s17") + T(x, 42, GT[0][1], "t2");
      s += `<rect x="0" y="0" width="${bw}" height="66" class="q1"/>` + T(cx, 40, N + "개", "mid s22"); y = 66;
      for (let i = 1; i < 5; i++) { const r = items(g[i].out, x, y + 34, w, names, i * 4), h = Math.max(96, 48 + r.h + 14), a = ww(g[i - 1]) / 2, b = ww(g[i]) / 2;
        s += T(x, y + 22, g[i].out.length ? `다음 관문에서 멈춤 ${g[i].out.length}개` : "모두 다음으로 감", "t2 s16") + r.s;
        s += `<path d="M${n1(cx - a)},${n1(y)}V${n1(y + h - 50)}C${n1(cx - a)},${n1(y + h - 20)} ${n1(cx - b)},${n1(y + h - 24)} ${n1(cx - b)},${n1(y + h)}H${n1(cx + b)}C${n1(cx + b)},${n1(y + h - 24)} ${n1(cx + a)},${n1(y + h - 20)} ${n1(cx + a)},${n1(y + h - 50)}V${n1(y)}Z" class="q${i}"/>`;
        y += h; s += `<path d="M0,${n1(y)}H${n1(cx - b)}M${n1(cx + b)},${n1(y)}H${n1(W)}" class="kL"/>` + T(x, y + 28, GT[i][0], "b s17") + T(x, y + 50, fit(GT[i][1], w, 15), "t2") + `<rect x="${n1(cx - b)}" y="${n1(y)}" width="${n1(b * 2)}" height="66" class="q${i + 1}"/>` + (b < 32 ? `<rect x="${cx - 30}" y="${n1(y + 16)}" width="60" height="36" rx="10" class="bgf edge"/>` : "") + T(cx, y + 42, g[i].in.length + "개", `mid s22 ${i === 4 && b >= 32 ? "white" : ""}`); y += 66; }
      const r = items(g[4].in, x, y + 6, w, names, 20); s += r.s; H = y + r.h + 16; }
    el.innerHTML = svg(W, H, s, "관문별로 남은 API") + (unk.length ? `<div class="side" style="margin-top:20px"><h3>측정 안 된 ${unk.length}개는 관문에 넣지 않았습니다</h3>${svg(Math.min(W - 36, 420), items(unk, 0, 6, Math.min(W - 36, 420), false).h + 10, items(unk, 0, 6, Math.min(W - 36, 420), false).s, "측정 안 된 API")}</div>` : ""); },
  thumb(D) { const g = gates(D), N = g[0].in.length; let s = ""; g.forEach((q, i) => { const h = Math.max(4, 104 * q.in.length / N), x = 20 + i * 52; if (i < 4) { const k = Math.max(4, 104 * g[i + 1].in.length / N); s += `<path d="M${x},${n1(85 - h / 2)}h28L${x + 52},${n1(85 - k / 2)}v${n1(k)}L${x + 28},${n1(85 + h / 2)}h-28Z" class="q${i + 1}"/>`; } else s += `<rect x="${x}" y="${n1(85 - h / 2)}" width="52" height="${n1(h)}" class="q5"/>`; if (i) s += `<path d="M${x},20V${n1(85 - h / 2)}M${x},${n1(85 + h / 2)}V150" class="kL"/>`; }); return s; }
});

/* ---------- 4. 꽃잎: 업무가 꽃, API가 꽃잎, 꽃잎이 찬 길이가 커버리지 ---------- */
let clip = 0;
const petal = (R, n) => { const r0 = R * .3, L = R - r0, hw = Math.min(R * .3, R * .72 * Math.tan(Math.min(Math.PI / n, 1)) * .84) * 1.3;
  return `M${n1(r0)},0C${n1(r0 + L * .3)},${n1(-hw)} ${n1(R)},${n1(-hw)} ${n1(R)},0C${n1(R)},${n1(hw)} ${n1(r0 + L * .3)},${n1(hw)} ${n1(r0)},0Z`; };
const flower = (l, R, live, k = 0) => { const p = petal(R, l.length); return l.map((a, i) => { const id = "c" + (++clip), r0 = R * .3, q = r0 + (R - r0) * (a.p01 || 0);
  return `<g transform="rotate(${n1(-90 + 360 / l.length * i)})"><g class="a" style="--i:${k + i * 2}" ${live ? da(a) : ""}><path d="${p}" class="${a.st === "n" ? "fn" : a.st === "x" ? "fx" : "pt"}"/>${a.h ? `<clipPath id="${id}"><circle r="${n1(q)}"/></clipPath><path d="${p}" class="fu" clip-path="url(#${id})"/>` : ""}</g></g>`; }).join(""); };
App.add({
  id: "petal", name: "꽃잎", best: "업무끼리 견주기 좋고, 덜 찬 업무가 모양으로 드러납니다.", sort: "d",
  reset() { this.sort = "d"; },
  head(D) { const l = D.doms.filter(d => d.c.pct !== null).sort((a, b) => b.c.pct - a.c.pct); return [`${jo(l[0].d, "은", "는")} ${l[0].c.pct}% 찼고 ${jo(l.at(-1).d, "은", "는")} ${l.at(-1).c.pct}%입니다`, "꽃 하나가 업무, 꽃잎 하나가 API입니다. 파란색이 가운데에서 바깥으로 찬 길이가 커버리지입니다. 꽃 가운데를 누르면 API 목록이 나옵니다."]; },
  tools() { return seg("ps", [["d", "업무 순서"], ["low", "낮은 순"]], this.sort); },
  on(a, b) { this.sort = b; App.repaint(); },
  draw(el, D, W) { const n = D.doms.length, cols = W < 520 ? 2 : W < 900 ? 3 : n > 5 ? 5 : 3, cw = W / cols, R = Math.min(cw / 2 - 6, 150), ch = 2 * R + 66; let l = D.doms.map((d, k) => [d, k]); if (this.sort === "low") l.sort((a, b) => (a[0].c.pct ?? 999) - (b[0].c.pct ?? 999));
    el.innerHTML = svg(W, ch * Math.ceil(n / cols), l.map(([d, k], i) => { const last = n % cols, off = i >= n - last && last ? (cols - last) / 2 : 0;
      return `<g transform="translate(${n1(cw * (i % cols + .5 + off))},${n1(ch * Math.floor(i / cols) + R + 4)})">${flower(d.l, R, true, i * 3)}<g ${doo("dom:" + k, d.d + " 목록")}><circle r="${n1(R * .28)}" class="card"/>${T(0, 6, d.c.pct === null ? "?" : d.c.pct + "%", R < 90 ? "mid b s16" : "mid s22")}<rect x="${n1(-cw / 2 + 4)}" y="${n1(R + 4)}" width="${n1(cw - 8)}" height="50" rx="10" class="hit"/>${T(0, R + 25, d.d, "mid b s17")}${T(0, R + 46, `${d.l.length}개${d.c.none ? `, 없음 ${d.c.none}` : ""}${d.c.unk ? `, 측정 안 됨 ${d.c.unk}` : ""}`, "mid t2 s14")}</g></g>`; }).join(""), "업무별 꽃"); },
  thumb(D) { return [1, 2, 4].map((k, i) => `<g transform="translate(${54 + i * 96},85)">${flower(D.doms[k].l, 46, false)}</g>`).join(""); }
});
}
