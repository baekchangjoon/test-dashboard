// 직접 조합: 팩터마다 값을 골라 같은 조합의 테스트가 있는지 본다
{
const run = (E, c) => { // 처리 순서대로 걸어가다 요청을 끝내는 값에서 멈춘다
  const seen = {}; let stop = null;
  for (const f of E.factors) { const v = f.v[c[f.id]]; if (f.req && Object.entries(f.req).some(([k, l]) => !l.includes(c[k]))) continue; seen[f.id] = v; if (!v.cont) { stop = v; break; } }
  return {seen, stop}; };
const near = (E, seen) => E.tests.map((t, i) => [i, [...new Set([...Object.keys(seen), ...Object.keys(t.v)])].filter(k => t.v[k] !== seen[k]?.id)]).sort((a, b) => a[1].length - b[1].length)[0];
const cell = (E, p, a, b) => p.c[E.f[p.a].dom.indexOf(a) * E.f[p.b].dom.length + E.f[p.b].dom.indexOf(b)];
const untried = (E, seen) => E.pairs.filter(p => seen[p.a] && seen[p.b] && cell(E, p, seen[p.a], seen[p.b]) === 0);
const short = (E, id) => E.f[id].s;
App.add({
  id: "mix", c: null, roll: false,
  reset() { this.c = null; },
  base(E) { return Object.fromEntries(E.factors.map(f => [f.id, f.base])); },
  // 처음 보이는 조합: 각각은 테스트가 있지만 함께 시험한 적 없는 두 값. 없으면 기준값
  opening(E) { const c = this.base(E);
    for (const p of E.pairs) for (const a of E.f[p.a].dom) for (const b of E.f[p.b].dom) if (a.id !== c[p.a] && b.id !== c[p.b] && a.t.length && b.t.length && cell(E, p, a, b) === 0) return {...c, [p.a]: a.id, [p.b]: b.id};
    return c; },
  head() { return ["이 조합을 시험한 테스트가 있을까요?", "팩터마다 값을 골라 보세요. 같은 테스트가 있으면 이름이, 없으면 가장 가까운 테스트와 아직 함께 시험하지 않은 값의 쌍이 나옵니다."]; },
  on(a, b, E) {
    if (a === "base") this.c = this.base(E);
    if (a === "dice") { let best = null, bs = -1; for (let i = 0; i < 60; i++) { const c = this.base(E); [...E.factors].sort(() => Math.random() - .5).slice(0, 3).forEach(f => { const l = f.dom.filter(v => v.cont && v.id !== f.base); if (l.length) c[f.id] = l[Math.floor(Math.random() * l.length)].id; }); const n = untried(E, run(E, c).seen).length; if (n > bs) { bs = n; best = c; } } this.c = best; this.roll = true; }
    App.paint(true); this.roll = false;
  },
  draw(el, E, W) {
    const c = this.c ||= this.opening(E), {seen, stop} = run(E, c), [ti, diff] = near(E, seen), un = untried(E, seen), t = E.tests[ti], list = Object.values(seen), gone = list.filter(v => ["w", "m"].includes(st(v)));
    const exp = stop ? stop.exp || E.tests[stop.t[0]]?.out : null, odd = list.filter(v => v.id !== v.f.base && v.exp).map(v => `${v.f.s}: ${v.exp}`);
    const gw = (W - 32) / E.factors.length, x = i => gw * (i + .5), dots = E.factors.map((f, i) => i ? `<line x1="${n1(x(i) - gw)}" x2="${n1(x(i))}" y1="18" y2="18" class="${seen[f.id] ? "uL" : "ln"}" stroke-width="4"/>` : "").join("") +
      E.factors.map((f, i) => { const v = seen[f.id]; return v ? `<circle cx="${n1(x(i))}" cy="18" r="11" class="f${st(v)}" ${dv(v)}/>${v === stop ? `<path d="M${n1(x(i) - 4.5)},13.5l9,9m0,-9l-9,9" class="kL" style="stroke-width:3px;pointer-events:none"/>` : ""}` : `<circle cx="${n1(x(i))}" cy="18" r="6" class="fg"/>`; }).join("");
    el.innerHTML = `<div class="cap" aria-live="polite">${svg(W - 32, 36, dots, "요청이 지나는 단계")}<h2 style="margin-top:12px">${diff.length ? "같은 테스트가 없습니다" : "같은 테스트가 있습니다"}</h2>
<p>${stop ? `${esc(stop.f.label)}에서 끝납니다.${exp ? ` 예상: ${esc(exp.replace(/\.$/, ""))}.` : ""}` : `끝까지 처리될 조합입니다.${odd.length ? " " + esc(odd.map(s => s.replace(/\.$/, "")).join(", ")) + "." : ""}`}</p>
<p style="color:var(--ink)">${diff.length ? "가장 가까운 테스트" : "테스트"}: <button class="plain" data-t="${E.i}|${ti}">${esc(t.n)}</button>${diff.length ? `<br>다른 점: ${esc(diff.map(k => short(E, k)).join(", "))}` : ""}</p>
${gone.length ? `<p style="color:var(--ink)"><b>어떤 테스트도 안 쓴 값:</b> ${esc(gone.map(v => v.f.s + " = " + v.label).join(", "))}</p>` : ""}
${un.length ? `<p style="color:var(--ink)"><b>함께 시험한 적 없는 쌍 ${un.length}개:</b> ${esc(un.slice(0, 4).map(p => `${short(E, p.a)} × ${short(E, p.b)}`).join(", "))}${un.length > 4 ? " 등" : ""}</p>` : ""}
<div class="tools"><button class="btn main" data-do="dice:1">안 해 본 조합 뽑기</button><button class="btn" data-do="base:1">기준값으로</button></div></div>
<div class="mix">${E.factors.map(f => { const v = f.v[c[f.id]], s = st(v); return `<label class="${seen[f.id] ? "" : "cut "}${s === "w" || s === "m" ? "gap" : v.id !== f.base ? "chg" : ""}${this.roll ? " roll" : ""}">${esc(f.label)}${seen[f.id] ? "" : " (여기까지 안 옴)"}<select id="mx-${f.id}">${f.dom.map(o => `<option value="${esc(o.id)}"${o === v ? " selected" : ""}>${esc(o.label)}${["w", "m"].includes(st(o)) ? " (빠진 값)" : ""}</option>`).join("")}</select></label>`; }).join("")}</div>`;
    $$(".mix select", el).forEach(s => s.onchange = () => { this.c[s.id.slice(3)] = s.value; App.paint(true); $("#" + s.id).focus({preventScroll: true}); });
  }
});
}
App.start();
