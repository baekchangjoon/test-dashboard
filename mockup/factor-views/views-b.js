// 5 눈금자, 6 조합 삼각표, 7 직접 조합
{
/* ---------- 5. rulers: values placed on the range the code accepts ---------- */
// Hand-placed ticks: [value id, position, tick text]; ok = accepted span. Not to scale. Values not listed here have no place on the range.
const RANGE = {
  amount: {ok: [0, 5], unit: "금액 크기", at: [["min", 0, "-2147483648"], ["negative", 1, "음수"], ["zero", 2, "0"], ["decimal", 3, "10.5"], ["positive", 4, "1000"], ["max", 5, "2147483647"], ["over_max", 6, "2147483648"]]},
  phoneValue: {ok: [1, 4], unit: "글자 수", at: [["empty", 0, "0자"], ["len1", 1, "1자"], ["len11", 2, "11자"], ["len12", 3, "12자"], ["multibyte12", 4, "한글 12자"], ["len13", 5, "13자"]]},
  giftNo: {ok: [0, 3], unit: "글자 수", at: [["empty", 0, "0자"], ["len1", 1, "1자"], ["new", 2, "보통"], ["len20", 3, "20자"], ["len21", 4, "21자"], ["huge", 5, "10KB"]]},
  orderAmount: {ok: [0, 2], unit: "금액 크기", at: [["negative", 0, "음수"], ["zero", 1, "0"], ["positive", 2, "양수"]]}};
const ruler = (f, W, live) => { const g = RANGE[f.id], n = g.at.length, pad = live ? 46 : 14, X = i => pad + i * (W - 2 * pad) / (n - 1 || 1), y = live ? 62 : 20, half = (X(1) - X(0)) / 2, x0 = Math.max(4, X(g.ok[0]) - half * .8), x1 = Math.min(W - 4, X(g.ok[1]) + half * .8);
  return `<line x1="4" x2="${W - 4}" y1="${y}" y2="${y}" class="ln" style="stroke-width:3px"/><rect x="${n1(x0)}" y="${y - 15}" width="${n1(x1 - x0)}" height="30" rx="15" class="tint"/>` +
    g.at.map(([id, i, tx], k) => { const v = f.v[id], dy = k % 2 ? 42 : -26; return (live ? `<line x1="${n1(X(i))}" x2="${n1(X(i))}" y1="${y}" y2="${y + (k % 2 ? 28 : -20)}" class="ln"/>` + T(Math.max(tw(tx) / 2 + 1, Math.min(W - tw(tx) / 2 - 1, X(i))), y + dy, tx, "mid" + (st(v) === "u" ? "" : " b")) : "") + (live ? mark(v, X(i), y, 11, k * 3) : `<circle cx="${n1(X(i))}" cy="${y}" r="6" class="f${st(v)}"/>`); }).join(""); };
const strip = (l, W) => { const w = Math.min(64, W / l.length); return l.map((v, i) => `<rect x="${n1(i * w + 2)}" y="2" width="${n1(w - 4)}" height="30" rx="7" class="f${st(v)} a" style="--i:${i * 2}" ${dv(v)}/>`).join(""); };
App.add({
  id: "ruler", name: "눈금자", best: "숫자와 길이의 허용 범위, 그 경계를 시험했는지 보입니다.",
  head(E) { const r = E.factors.filter(f => RANGE[f.id]).flatMap(f => RANGE[f.id].at.map(a => f.v[a[0]])), c = cnt(r);
    return [`범위가 있는 값 ${c.n}개 중 ${c.miss}개가 빠졌습니다`, "하늘색 구간이 서버가 받아들이는 범위이고, 구간 밖은 거절되는 값입니다. 눈금 간격은 실제 비율이 아니라 순서만 나타냅니다. 범위가 없는 값은 아래에 칸으로 모았습니다."]; },
  draw(el, E, W, m) {
    const rg = E.factors.filter(f => RANGE[f.id]), rest = known(E).filter(f => !RANGE[f.id]);
    const names = l => { const g = l.filter(v => st(v) !== "u"); return g.length ? `<p style="font-size:16px"><b>빠짐</b> ${g.map(v => esc(v.label)).join(", ")}</p>` : `<p style="font-size:16px;color:var(--mute)">모두 있음</p>`; };
    el.innerHTML = rg.map(f => { const on = new Set(RANGE[f.id].at.map(a => a[0])), off = f.dom.filter(v => !on.has(v.id));
      return `<section style="margin-bottom:34px"><h2>${esc(f.label)}</h2><p style="color:var(--mute);font-size:16px">${RANGE[f.id].unit}</p>${svg(W, 116, ruler(f, W, true), f.label + " 범위")}${off.length ? `<p style="margin:4px 0 6px;color:var(--mute);font-size:16px">크기로 잴 수 없는 값</p>${svg(Math.min(W, 64 * off.length), 34, strip(off, Math.min(W, 64 * off.length)), f.label + " 그 밖의 값")}${names(off)}` : ""}</section>`; }).join("") +
      `<h2 style="margin-top:8px">범위 없이 종류만 있는 팩터</h2><div style="display:grid;gap:20px 34px;grid-template-columns:repeat(auto-fill,minmax(min(100%,330px),1fr));margin-top:14px">${rest.map(f => { const w = Math.min(W, m ? W : 330); return `<div><h3 style="margin-bottom:6px">${esc(f.label)}</h3>${svg(w, 34, strip(f.dom, w), f.label)}${names(f.dom)}</div>`; }).join("")}</div>`;
  },
  thumb() { return ["amount", "phoneValue", "giftNo"].map((k, i) => `<g transform="translate(20,${18 + i * 48})">${ruler(FD[0].f[k], 260, false)}</g>`).join(""); }
});

/* ---------- 6. pairs: which two factors were ever tried together ---------- */
const share = p => p.k / p.n, step = p => !p.n ? "" : "q" + Math.min(5, 1 + Math.floor(share(p) * 4.999));
const byGap = E => E.pairs.filter(p => p.n > p.k).sort((a, b) => (b.n - b.k) - (a.n - a.k));
App.add({
  id: "pair", name: "조합 삼각표", best: "두 팩터를 함께 시험하지 않은 곳이 어디인지 보입니다.", nokey: true, p: null, note: "",
  reset() { this.p = null; this.note = ""; },
  head(E) { const n = E.pairs.reduce((a, p) => a + p.n, 0), k = E.pairs.reduce((a, p) => a + p.k, 0);
    return [`함께 넣을 수 있는 두 값의 조합 ${n}개 중 ${k}개만 시험했습니다`, "칸 하나가 팩터 두 개의 만남입니다. 진할수록 그 둘의 값을 여러 가지로 섞어 봤다는 뜻입니다. 칸을 누르면 값끼리의 조합이 펼쳐집니다."]; },
  on(a, b, E) {
    if (a === "pp") { this.p = +b; this.note = ""; }
    if (a === "nx") { const l = byGap(E), i = l.indexOf(E.pairs[this.p ?? E.pairs.indexOf(l[0])]); this.p = E.pairs.indexOf(l[(i + 1) % l.length]); this.note = ""; }
    if (a === "cell") { const [i, j] = b.split(",").map(Number), p = E.pairs[this.p ?? E.pairs.indexOf(byGap(E)[0])], A = E.f[p.a].dom, B = E.f[p.b].dom, h = p.c[i * B.length + j];
      this.note = `<b>${esc(p2(E, p.a))} = ${esc(A[i].label)}, ${esc(p2(E, p.b))} = ${esc(B[j].label)}</b><p>${Array.isArray(h) ? `함께 넣은 테스트 ${h.length}개: ${h.slice(0, 3).map(x => esc(E.tests[x].n)).join(", ")}${h.length > 3 ? " 등" : ""}` : "두 값을 함께 넣은 테스트가 없습니다."}</p>`; }
    App.repaint();
  },
  draw(el, E, W0, m) {
    const two = W0 >= 1000, W = two ? 640 : W0, V = two ? W0 - 690 : W0, t0 = m ? 30 : 62, F = known(E), N = F.length, lw = m ? 92 : 130, c = Math.min(54, (W - lw - (m ? 6 : 60)) / (N - 1)), at = {}; E.pairs.forEach((p, i) => { at[p.a + p.b] = at[p.b + p.a] = [p, i]; });
    const cur = this.p ?? E.pairs.indexOf(byGap(E)[0]), P = E.pairs[cur]; let s = "";
    for (let i = 1; i < N; i++) { s += T(0, t0 + (i - 1) * c + c / 2 + 5, F[i].s, i && (F[i].id === P.a || F[i].id === P.b) ? "b" : "");
      for (let j = 0; j < i; j++) { const [p, k] = at[F[i].id + F[j].id], x = lw + j * c, y = t0 + (i - 1) * c;
        s += p.n ? `<g ${doo("pp:" + k, `${F[j].s}와 ${F[i].s}, ${p.n}개 중 ${p.k}개 시험`)}><rect x="${n1(x + 1.5)}" y="${n1(y + 1.5)}" width="${n1(c - 3)}" height="${n1(c - 3)}" rx="5" class="${step(p)} a ${k === cur ? "sel" : ""}" style="--i:${i + j}"/>${c >= 44 ? T(x + c / 2, y + c / 2 + 5, Math.round(share(p) * 100) + "%", "mid s14 " + (share(p) > .6 ? "white" : "")) : ""}</g>` : `<circle cx="${n1(x + c / 2)}" cy="${n1(y + c / 2)}" r="2.5" class="fg"/>`; }
    }
    for (let j = 0; j < N - 1; j++) { const x = lw + j * c + c / 2, on = F[j].id === P.a || F[j].id === P.b; if (!m) s += `<g transform="translate(${n1(x)},${n1(t0 - 6 + j * c)}) rotate(-32)">${T(0, 0, F[j].s, on ? "b" : "t2")}</g>`; else if (j === N - 1 || on) s += T(Math.min(x + 4, W - tw(F[j].s) * 1.06), t0 - 8 + j * c, F[j].s, "b"); }
    // value x value grid for the chosen pair; rows = factor with longer labels, only values that can be combined
    const A = E.f[P.a].dom, B = E.f[P.b].dom, ce = (i, j) => P.c[i * B.length + j], okc = x => x === 0 || Array.isArray(x);
    let I = A.map((_, i) => i).filter(i => B.some((_, j) => okc(ce(i, j)))), J = B.map((_, j) => j).filter(j => A.some((_, i) => okc(ce(i, j)))), flip = J.length > I.length;
    const rows = flip ? J : I, cols = flip ? I : J, RD = flip ? B : A, CD = flip ? A : B, g = (r, q) => flip ? ce(q, r) : ce(r, q), id = (r, q) => flip ? q + "," + r : r + "," + q;
    const l2 = m ? 128 : V < 600 ? 176 : 240, z = Math.min(52, (V - l2 - (m ? 4 : 70)) / cols.length), top = m ? 30 : 104;
    let q = rows.map((r, i) => T(0, top + i * z + z / 2 + 5, fit(RD[r].label, l2 - 10), st(RD[r]) === "u" ? "" : "b") + cols.map((k, j) => { const h = g(r, k), x = l2 + j * z, y = top + i * z; if (!okc(h)) return `<circle cx="${n1(x + z / 2)}" cy="${n1(y + z / 2)}" r="2.5" class="fg"/>`;
      const t = Array.isArray(h); return `<g ${doo("cell:" + id(r, k), `${RD[r].label}, ${CD[k].label}, ${t ? "시험함" : "시험 안 함"}`)}><rect x="${n1(x + 2)}" y="${n1(y + 2)}" width="${n1(z - 4)}" height="${n1(z - 4)}" rx="6" class="${t ? "fu" : "missbox"} a" style="--i:${i + j}"/>${t && z >= 24 ? T(x + z / 2, y + z / 2 + 5, h.length, "mid white s14 b") : ""}</g>`; }).join("")).join("");
    q += cols.map((k, j) => m ? T(l2 + j * z + z / 2, 20, j + 1, "mid b") : `<g transform="translate(${n1(l2 + j * z + z / 2 - 2)},${top - 8}) rotate(-38)">${T(0, 0, fit(CD[k].label, 150), st(CD[k]) === "u" ? "t2" : "b")}</g>`).join("");
    el.innerHTML = `<p class="key"><span>적게 섞음</span>${[1, 2, 3, 4, 5].map(i => `<i style="background:var(--s${i});margin:3px -10px 0 0"></i>`).join("")}<span style="margin-left:8px">많이 섞음</span><span>· 함께 넣을 수 없음</span></p><div style="display:grid;gap:0 50px;grid-template-columns:${two ? "640px " : ""}minmax(0,1fr)"><div>` +
      svg(W, t0 + 6 + (N - 1) * c, s, "팩터 두 개씩의 조합") + `</div><div><div class="head" style="margin:${two ? 0 : 34}px 0 14px"><h2>${esc(E.f[P.a].label)} × ${esc(E.f[P.b].label)}</h2><p class="lead" style="margin:0">함께 넣을 수 있는 ${P.n}개 중 ${P.k}개를 시험했고 ${P.n - P.k}개가 비었습니다.</p><div class="tools"><button class="btn main" data-do="nx:1">빈 조합이 많은 다음 쌍 ›</button></div></div>` +
      `<p class="key"><span><i class="u"></i>함께 시험함 (숫자는 테스트 수)</span><span><i style="background:var(--missT);border:1.5px solid var(--miss)"></i>함께 시험한 적 없음</span></p>` + svg(V, top + rows.length * z + 4, q, "값끼리의 조합") +
      (m ? `<p style="margin-top:8px;font-size:16px;color:var(--mute)">${cols.map((k, j) => `<b style="color:var(--ink)">${j + 1}</b> ${esc(CD[k].label)}`).join(" · ")}</p>` : "") + `<div class="cap" style="margin-top:16px" id="pnote">${this.note || "<p style='margin:0'>칸을 누르면 어떤 두 값인지와 해당 테스트가 나옵니다.</p>"}</div></div></div>`;
  },
  thumb() { const E = FD[0], F = known(E), at = {}; E.pairs.forEach(p => { at[p.a + p.b] = at[p.b + p.a] = p; }); let s = "";
    for (let i = 1; i < F.length; i++) for (let j = 0; j < i; j++) { const p = at[F[i].id + F[j].id]; if (p.n) s += `<rect x="${72 + j * 15}" y="${10 + (i - 1) * 15}" width="13" height="13" rx="2.5" class="${step(p)}"/>`; else s += `<circle cx="${78.5 + j * 15}" cy="${16.5 + (i - 1) * 15}" r="1.5" class="fg"/>`; } return s; }
});
const p2 = (E, id) => E.f[id].s;

/* ---------- 7. mix: choose a value per factor and see whether any test does the same ---------- */
const run = (E, c) => { // walk the factors in processing order until a value ends the request
  const seen = {}; let stop = null;
  for (const f of E.factors) { const v = f.v[c[f.id]]; if (f.req && Object.entries(f.req).some(([k, l]) => !l.includes(c[k]))) continue; seen[f.id] = v; if (!v.cont) { stop = v; break; } }
  return {seen, stop}; };
const near = (E, seen) => E.tests.map((t, i) => { const ids = new Set([...Object.keys(seen), ...Object.keys(t.v)]); return [i, [...ids].filter(k => t.v[k] !== seen[k]?.id)]; }).sort((a, b) => a[1].length - b[1].length)[0];
const untried = (E, seen) => E.pairs.filter(p => { const a = seen[p.a], b = seen[p.b]; if (!a || !b) return false; const B = E.f[p.b].dom; return p.c[E.f[p.a].dom.indexOf(a) * B.length + B.indexOf(b)] === 0; });
App.add({
  id: "mix", name: "직접 조합", best: "값을 직접 골라 그 조합의 테스트가 있는지 바로 확인합니다.", nokey: true, c: null, roll: false,
  reset() { this.c = null; },
  base(E) { return Object.fromEntries(E.factors.map(f => [f.id, f.base])); },
  head() { return ["이 조합을 시험한 테스트가 있을까요?", "팩터마다 값을 골라 보세요. 같은 테스트가 있으면 이름이, 없으면 가장 가까운 테스트와 아직 함께 시험하지 않은 값의 쌍이 나옵니다."]; },
  on(a, b, E) {
    if (a === "base") this.c = this.base(E);
    if (a === "dice") { let best = null, bs = -1; for (let i = 0; i < 60; i++) { const c = this.base(E), fs = [...E.factors].sort(() => Math.random() - .5).slice(0, 3); fs.forEach(f => { const l = f.dom.filter(v => v.cont && v.id !== f.base); if (l.length) c[f.id] = l[Math.floor(Math.random() * l.length)].id; }); const n = untried(E, run(E, c).seen).length; if (n > bs) { bs = n; best = c; } } this.c = best; this.roll = true; }
    App.repaint(); this.roll = false;
  },
  draw(el, E, W, m) {
    if (!this.c) { this.c = this.base(E); if (E.f.amount) { this.c.amount = "zero"; this.c.payment = "delay"; } else { this.c.orderId = "duplicate_param"; this.c.orderStatus = "COMPLETED"; } }
    const c = this.c, {seen, stop} = run(E, c), [ti, diff] = near(E, seen), un = untried(E, seen), t = E.tests[ti], gone = Object.values(seen).filter(v => st(v) !== "u");
    const exp = stop ? stop.exp || E.tests[stop.t[0]]?.out : null, odd = Object.values(seen).filter(v => v.id !== v.f.base && v.exp).map(v => `${v.f.s}: ${v.exp}`);
    const N = E.factors.length, gw = (W - 32) / N, dots = E.factors.map((f, i) => { const v = seen[f.id], x = gw * (i + .5); return (i ? `<line x1="${n1(x - gw)}" x2="${n1(x)}" y1="18" y2="18" class="${v ? "uL" : "ln"}" stroke-width="4"/>` : ""); }).join("") +
      E.factors.map((f, i) => { const v = seen[f.id], x = gw * (i + .5); return `<circle cx="${n1(x)}" cy="18" r="11" class="${!v ? "bgf" : "f" + st(v)}" ${v ? dv(v) : ""}/>${!v ? `<circle cx="${n1(x)}" cy="18" r="6" class="fg"/>` : v === stop ? `<path d="M${n1(x - 4.5)},13.5l9,9m0,-9l-9,9" class="kL" style="stroke-width:3px"/>` : ""}`; }).join("");
    el.innerHTML = `<div class="cap" aria-live="polite">${svg(W - 32, 36, dots, "요청이 지나는 단계")}<h2 style="margin-top:12px">${diff.length ? "같은 테스트가 없습니다" : "같은 테스트가 있습니다"}</h2>
<p>${stop ? `${esc(stop.f.label)}에서 거절됩니다.${exp ? ` 예상 응답은 ${esc(exp)}.` : ""}` : `끝까지 처리될 조합입니다.${odd.length ? " " + esc(odd.join(", ")) + "." : ""}`}</p>
<p style="color:var(--ink)">${diff.length ? "가장 가까운 테스트" : "테스트"}: <button data-t="${E.i}|${ti}" style="border:0;background:none;padding:6px 0;text-align:left;text-decoration:underline;font-weight:600;overflow-wrap:anywhere">${esc(t.n)}</button>${diff.length ? `<br>다른 점: ${esc(diff.map(k => p2(E, k)).join(", "))}` : ""}</p>
${gone.length ? `<p style="color:var(--ink)"><b>어떤 테스트도 안 쓴 값:</b> ${esc(gone.map(v => v.f.s + " = " + v.label).join(", "))}</p>` : ""}
${un.length ? `<p style="color:var(--ink)"><b>함께 시험한 적 없는 쌍 ${un.length}개:</b> ${esc(un.slice(0, 4).map(p => `${p2(E, p.a)} × ${p2(E, p.b)}`).join(", "))}${un.length > 4 ? " 등" : ""}</p>` : ""}
<div class="tools"><button class="btn main" data-do="dice:1">안 해 본 조합 뽑기</button><button class="btn" data-do="base:1">기준값으로</button></div></div>
<div class="mix">${E.factors.map(f => { const v = f.v[c[f.id]]; return `<label class="${seen[f.id] ? "" : "cut "}${st(v) !== "u" ? "gap" : v.id !== f.base ? "chg" : ""}${this.roll ? " roll" : ""}">${esc(f.label)}${seen[f.id] ? "" : " (여기까지 안 옴)"}<select id="mx-${f.id}">${f.dom.map(o => `<option value="${esc(o.id)}"${o === v ? " selected" : ""}>${esc(o.label)}${st(o) === "u" ? "" : " (빠진 값)"}</option>`).join("")}</select></label>`; }).join("")}</div>`;
    $$(".mix select", el).forEach(x => x.onchange = () => { this.c[x.id.slice(3)] = x.value; App.repaint(); $("#" + x.id).focus({preventScroll: true}); });
  },
  thumb() { let s = ""; [["fu", 70], ["fu", 44], ["fw", 88], ["fu", 58]].forEach(([c, w], i) => { const y = 16 + i * 36; s += `<rect x="24" y="${y}" width="150" height="28" rx="8" class="bgf"/><rect x="24" y="${y}" width="150" height="28" rx="8" class="ln"/><circle cx="42" cy="${y + 14}" r="6" class="${c}"/><rect x="58" y="${y + 10}" width="${w}" height="8" rx="4" class="fg"/><path d="M156,${y + 11}l5,6l5,-6" class="uL" stroke-width="2"/>`; });
    return s + `<path d="M190,85H216m-9,-9l9,9l-9,9" class="kL" style="stroke-width:3px"/><circle cx="250" cy="85" r="26" class="fw"/>${T(250, 92, "?", "mid s22")}`; }
});
}
