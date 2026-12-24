// API 커버리지 화면 셋: 주소 나무, 넓이 지도, 노선도. 목업의 시안 6, 5, 2를 옮겼다.
// D.yn이면 응답 갈래가 아니라 "이 주소를 부르는 테스트가 있는지"만 아는 데이터라, 비율 대신 있음/없음과 개수로 적는다.
const ApiViews = (() => {
let box;
const $ = (s, r = box) => r.querySelector(s), $$ = (s, r = box) => [...r.querySelectorAll(s)];
const sum = l => { const k = l.filter(a => a.st !== "x"), h = k.reduce((s, a) => s + a.h, 0), n = k.reduce((s, a) => s + a.n, 0), c = q => l.filter(a => a.st === q).length;
  return {all: l.length, known: k.length, h, n, pct: n ? Math.round(100 * h / n) : null, none: c("n"), part: c("p"), full: c("f"), unk: c("x"), hit: c("p") + c("f")}; };
const prep = (p, d) => { const src = d || TD.shop, yn = d?.basis === "yn", D = {name: d ? p.n : src.name, fake: !d, yn, note: d ? d.note : "", many: src.apis.length > 60 || new Set(src.apis.map(a => a.d)).size > 12};
  D.apis = src.apis.map((x, i) => { const o = yn ? [{l: "이 주소를 부르는 테스트", y: x.T.length > 0}] : x.o, n = o.length, h = o.filter(q => q.y).length; return {...x, o, i, n, h, yn, nt: x.T?.length, p01: x.u ? null : h / n, pct: x.u ? null : Math.round(100 * h / n), st: x.u ? "x" : !h ? "n" : h === n ? "f" : "p"}; });
  D.doms = [...new Set(D.apis.map(a => a.d))].map(d => { const l = D.apis.filter(a => a.d === d); return {d, l, c: sum(l)}; }); D.c = sum(D.apis);
  D.root = (() => { const l = D.apis.map(a => a.p.split("/").slice(1)), r = []; while (l.length > 1 && l.every(x => x.length > r.length + 1 && x[r.length] === l[0][r.length])) r.push(l[0][r.length]); return r; })();
  return D; };
const ptxt = a => a.st === "x" ? "?" : a.st === "n" ? "없음" : a.yn ? "있음" : a.pct + "%";
const share = (D, c) => D.yn ? `${c.hit}/${c.known}` : `${c.pct ?? "?"}%`;
// 비율(0~1)을 색 단계로
const band = p => p === null ? "x" : p === 0 ? "n" : p < .395 ? 1 : p < .695 ? 2 : p < 1 ? 3 : 4;
const tw = (s, z = 15) => [...String(s)].reduce((a, c) => a + (c.charCodeAt(0) > 0x2e80 ? .89 : /[ .,'·()\-:;|il\/]/.test(c) ? .33 : /[A-Z0-9_→%]/.test(c) ? .66 : .57), 0) * z;
const fit = (s, w, z = 15) => { s = String(s); if (tw(s, z) <= w) return s; while (s && tw(s + "…", z) > w) s = s.slice(0, -1); return s ? s.trimEnd() + "…" : ""; };
const jo = (w, a, b) => { const c = w.charCodeAt(w.length - 1) - 0xac00; return w + (c >= 0 && c % 28 ? a : b); };
const n1 = x => Math.round(x * 10) / 10;
const T = (x, y, s, c = "", more = "") => `<text x="${n1(x)}" y="${n1(y)}" class="${c}" ${more}>${esc(s)}</text>`;
const say = a => `${a.s}, ${a.m} ${a.p}, ${a.st === "x" ? "측정 안 됨" : a.yn ? (a.h ? `테스트 ${a.nt}개` : "테스트 없음") : `응답 ${a.n}가지 중 ${a.h}가지 확인`}`;
const da = a => `data-a="${a.i}" tabindex="0" role="button" aria-label="${esc(say(a))}"`;
const doo = (a, l) => `data-do="${esc(a)}" tabindex="0" role="button" aria-label="${esc(l)}"`;
const svg = (w, h, s, l) => `<svg width="${n1(w)}" height="${n1(h)}" viewBox="0 0 ${n1(w)} ${n1(h)}" role="group" aria-label="${esc(l)}">${s}</svg>`;
const arc = (x, y, r, q) => { if (q >= 1) return `<circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r)}" class="R"/>`; const t = q * 2 * Math.PI, a = [x + r * Math.sin(t), y - r * Math.cos(t)];
  return `<path d="M${n1(x)},${n1(y - r)}A${n1(r)},${n1(r)} 0 ${q > .5 ? 1 : 0} 1 ${a.map(n1)}" class="R"/>`; };
// 고리: 파란 부분이 확인한 비율. 테스트가 없으면 주황 빈 원, 측정 안 됨은 물음표가 든 회색 원.
const ring = (a, x, y, r, i = 0, sw = r * .42) => { const q = r - sw / 2;
  return `<g class="ring a s${a.st}" style="--i:${i}">` + (a.st === "x" ? `<circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r - 1)}" class="fx"/>${r >= 9 ? T(x, y + 5, "?", "mid s14 t2") : ""}` : a.st === "n" ? `<circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r - 1.2)}" class="fn"/>` :
    `<circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(q)}" class="tr" stroke-width="${n1(sw)}"/><g class="uL" stroke-width="${n1(sw)}">${arc(x, y, q, a.p01)}</g>`) + `</g>`; };
const mark = (a, x, y, r, i) => `<g ${da(a)}><circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r + 3)}" class="hit"/>${ring(a, x, y, r, i)}</g>`;
const low = l => [...l].sort((a, b) => (a.p01 ?? 9) - (b.p01 ?? 9) || b.n - a.n || a.i - b.i);
const rows = l => `<ul class="vals">${l.map(a => `<li><button data-a="${a.i}"><i class="dot ${a.st}"></i><span class="nm">${esc(a.s)}</span><span>${ptxt(a)}</span></button></li>`).join("")}</ul>`;

const V = {};
/* ---------- 2. 노선도: 업무가 노선, API가 역 ---------- */
const snake = (l, W, per, y0, rh) => l.map((a, i) => { const r = Math.floor(i / per), c = i % per, cw = W / per; return {a, r, x: cw * ((r % 2 ? per - 1 - c : c) + .5), y: y0 + r * rh}; });
const track = (p, W, rh) => p.slice(1).map((q, i) => { const o = p[i], bad = o.a.st === "n" || q.a.st === "n", x = o.a.st === "x" || q.a.st === "x", c = bad ? "mL" : x ? "xL" : "uL";
  if (o.r === q.r) return `<path d="M${n1(o.x)},${n1(o.y)}H${n1(q.x)}" class="${c}" stroke-width="5"/>`;
  const e = o.x > W / 2 ? W - 6 : 6, k = 26; return `<path d="M${n1(o.x)},${n1(o.y)}H${n1(e + (o.x > W / 2 ? -k : k))}Q${n1(e)},${n1(o.y)} ${n1(e)},${n1(o.y + k)}V${n1(q.y - k)}Q${n1(e)},${n1(q.y)} ${n1(e + (o.x > W / 2 ? -k : k))},${n1(q.y)}H${n1(q.x)}" class="${c}" stroke-width="5"/>`; }).join("");
V.line = ({
  i: 0,
  reset(D) { this.q = low(D.apis.filter(a => a.st !== "x")); this.i = this.q[0].i; },
  head(D) { const b = [...D.doms].filter(d => d.c.pct !== null).sort((a, b) => a.c.pct - b.c.pct)[0];
    return [D.c.none || D.c.part ? `${b.d} 노선이 가장 많이 비었어요 (${share(D, b.c)})` : "끊긴 노선이 없어요", "노선 하나가 업무, 역 하나가 API예요. 테스트가 없는 역 앞뒤는 점선으로 끊겨요. 역을 누르면 그 API의 팩터 화면으로 가요."]; },
  tools() { return `<button class="btn main" data-do="next">다음 빈 역으로</button><button class="btn" data-do="prev">이전</button>`; },
  on(a, b, D) { const k = this.q.findIndex(x => x.i === this.i), n = this.q.length; this.i = this.q[(k + (a === "next" ? 1 : n - 1)) % n].i; this.sel(D, true); },
  draw(el, D, W, m) {
    const per = m ? (D.fake ? 3 : 2) : Math.min(D.fake ? 10 : 6, Math.max(4, Math.floor(W / (D.fake ? 104 : 150)))), cw = W / per, rh = m ? 104 : 112, r = m ? 17 : 20; let y = 0, s = ""; this.P = {};
    D.doms.forEach((d, k) => { const p = snake(d.l, W, per, y + 74, rh), h = 74 + (p.at(-1).r + 1) * rh - 24;
      s += `<g ${doo("dom:" + k, d.d + " 목록")}><rect x="0" y="${y}" width="${W}" height="40" rx="10" class="cardf"/>${T(14, y + 26, d.d, "b s17")}${T(W - 14, y + 26, `${d.c.known}개 중 ${d.c.hit}개${D.yn ? "" : ` · ${share(D, d.c)}`}`, "end t2 s16")}</g>${track(p, W, rh)}` +
        p.map((q, i) => { this.P[q.a.i] = q; return `<g ${da(q.a)}><circle cx="${n1(q.x)}" cy="${n1(q.y)}" r="${r + 5}" class="bgf"/>${ring(q.a, q.x, q.y, r, i)}${T(q.x, q.y + r + 21, fit(q.a.s, cw - 8, 15), "mid s15")}${T(q.x, q.y + r + 40, q.a.st === "x" ? "측정 안 됨" : q.a.yn && q.a.h ? `테스트 ${q.a.nt}개` : ptxt(q.a), "mid t2 s14")}</g>`; }).join(""); y += h + 22; });
    el.innerHTML = `<div class="cap" aria-live="polite"></div>` + svg(W, y, s + `<g class="train" data-train><circle r="${r + 7}" class="kL"/></g>`, "업무별 API 노선"); this.sel(D);
  },
  sel(D, go) { const a = D.apis[this.i], q = this.P[a.i], miss = a.o.filter(o => o.y === false).map(o => o.l); $("[data-train]").setAttribute("style", `transform:translate(${n1(q.x)}px,${n1(q.y)}px)`);
    $(".cap").innerHTML = `<b>${esc(a.d)} · ${esc(a.s)} ${a.st === "x" ? "측정 안 됨" : a.st === "n" ? "테스트 없음" : a.yn ? `테스트 ${a.nt}개` : ptxt(a)}</b><p>${a.st === "x" ? "테스트 결과가 들어온 적이 없어요." : a.yn ? `${a.m} ${esc(a.p)}` : miss.length ? `빈 응답 ${miss.length}가지: ${esc(miss.slice(0, 3).join(", "))}${miss.length > 3 ? " 등" : ""}` : "모든 응답을 확인했어요."}</p><button class="btn" data-a="${a.i}" style="margin-top:10px">이 API의 팩터 보기 ›</button>`;
    if (go) $(`.stage svg [data-a="${a.i}"]`).scrollIntoView({block: "center", behavior: matchMedia?.("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth"}); },
});

const BC = {n: "fn", x: "fx", 1: "q1", 2: "q2", 3: "q3", 4: "q5"};
V.area = ({
  by: "n", key: false,
  reset() { this.by = "n"; },
  head(D) { if (D.yn) return [`API ${D.c.known}개 중 ${D.c.hit}개에 테스트가 있어요`, "칸 하나가 API예요. 진한 파랑은 부르는 테스트가 있고, 주황은 없어요. 누르면 그 API의 팩터 화면으로 가요."];
    const a = [...D.apis].filter(a => a.st !== "x").sort((a, b) => (b.n - b.h) - (a.n - a.h))[0]; return [`가장 크게 빈 API는 ${a.s}예요`, `칸 넓이가 코드에 적힌 응답 수이고, 진할수록 커버리지가 높아요. ${a.s}에는 응답이 ${a.n}가지 있는데 ${a.h ? a.h + "가지만 확인했어요" : "하나도 확인하지 못했어요"}.`]; },
  tools(D) { return D.yn ? "" : seg("by", [["n", "응답 수만큼"], ["1", "모두 같은 넓이"]], this.by) + `<p class="ramp"><span><i class="n"></i>없음</span><span><i class="b1"></i>1~39%</span><span><i class="b2"></i>40~69%</span><span><i class="b3"></i>70~99%</span><span><i class="b4"></i>100%</span>${D.c.unk ? `<span><i class="x"></i>측정 안 됨</span>` : ""}</p>`; },
  on(a, b) { this.by = b; paint(); },
  draw(el, D, W, m) { const val = a => this.by === "n" ? a.n : 1, k0 = D.apis.length, H = m ? Math.min(D.fake ? 1900 : 1000, 90 + k0 * 58) : Math.min(D.fake ? W * .82 : W * .56, 130 + k0 * 42); let i = 0;
    const s = squarify(D.doms.map((d, k) => ({d, k, v: d.l.reduce((s, a) => s + val(a), 0)})), 0, 0, W, H).map(g => { const x = g.x + 3, y = g.y + 3, w = g.w - 6, h = g.h - 6, d = g.q.d;
      return `<g ${doo("dom:" + g.q.k, d.d + " 목록")}><rect x="${n1(x)}" y="${n1(y)}" width="${n1(w)}" height="28" class="hit"/>${T(x + 4, y + 20, fit(d.d, w - 60, 17), "b s17")}${T(x + w - 4, y + 20, share(D, d.c), "end t2 s16")}</g>` + squarify(d.l.map(a => ({a, v: val(a)})), x, y + 30, w, h - 30).map(c => { const a = c.q.a, b = band(a.p01), cw = c.w - 3, ch = c.h - 3, z = cw > 130 && ch > 60 ? 16 : 14, wh = b === 4 ? "white" : "", nm = fit(a.s, cw - 14, z);
        return `<g ${da(a)}><rect x="${n1(c.x + 1.5)}" y="${n1(c.y + 1.5)}" width="${n1(cw)}" height="${n1(ch)}" rx="7" class="cl ${BC[b]} a" style="--i:${i++}"/>${ch > 27 && nm.replace("…", "").length > 1 ? T(c.x + 9, c.y + 22, nm, `s${z} ${wh}`) : ""}${ch > 48 && cw > 38 ? T(c.x + 9, c.y + 43, a.st === "x" ? "?" : ptxt(a), `b s${z} ${wh}`) : ""}</g>`; }).join(""); }).join("");
    el.innerHTML = svg(W, H, s, "응답 수로 나눈 넓이 지도"); },
});

/* ---------- 6. 주소 나무: URL이 가지를 치고, 가지 끝에 메서드가 달린다 ---------- */
const build = D => { const root = {k: "", label: "/" + D.root.join("/"), kids: [], apis: [], dep: 0}; let id = 0; root.id = id++;
  const kid = (p, k, label) => p.kids.find(q => q.k === k) || (p.kids.push({k, label, kids: [], apis: [], dep: p.dep + 1, id: id++, up: p}), p.kids.at(-1));
  D.doms.forEach((d, i) => d.l.forEach(a => { let n = root; if (D.fake) { n = kid(root, "#" + d.d, d.d); n.dom = 1; } a.p.split("/").slice(1 + D.root.length).filter(Boolean).forEach(s => n = kid(n, s, "/" + s)); n.apis.push(a); }));
  const all = n => n.all = [...n.apis, ...n.kids.flatMap(all)]; all(root); return root; };
V.tree = ({
  shut: null,
  reset(D) { this.t = build(D); this.shut = new Set(); if (D.fake) { const l = [...this.t.kids].sort((a, b) => sum(a.all).pct - sum(b.all).pct); l.slice(1).forEach(n => this.shut.add(n.id)); } },
  head(D) { const l = D.apis.filter(a => a.st === "n"); return [!l.length ? "테스트가 닿지 않은 주소가 없어요" : l.length === 1 ? `테스트가 닿지 않은 주소는 ${l[0].m} ${l[0].p} 하나예요` : `테스트가 닿지 않은 주소가 ${l.length}개 있어요`, `주소가 ${this.t.label}에서 갈라져요. 가지 굵기가 그 아래 API 수이고, 끝에 달린 칸이 메서드별 ${D.yn ? "테스트 유무" : "커버리지"}예요. 칸을 누르면 그 API의 팩터 화면으로 가요.`]; },
  tools() { return `<button class="btn" data-do="all:0">모두 펼치기</button><button class="btn" data-do="all:1">모두 접기</button>`; },
  on(a, b) { if (a === "fold") this.shut.has(+b) ? this.shut.delete(+b) : this.shut.add(+b); else { this.shut.clear(); if (+b) this.t.kids.forEach(n => n.kids.length && this.shut.add(n.id)); } paint(true); },
  draw(el, D, W, m) { const step = m ? 20 : 74, bw = m ? 102 : 118, bh = 38; let y = 0, br = "", s = "", i = 0; const x0 = 8;
    const go = n => { const x = x0 + n.dep * step, shut = this.shut.has(n.id) || (n.dep === 0 && false), c = sum(n.all), lw = tw(n.label, 17) * 1.08, fold = n.kids.length > 0 && n.dep > 0; let bx = x + 14 + lw + (fold ? 30 : 12), by = y; n.y = y + 24; n.x = x;
      const list = shut ? [] : n.apis; if (list.length && bx + bw * Math.min(list.length, m ? 2 : 1) > W) { bx = x + 14; by = y + 42; } const sx = bx;
      const roll = shut || n.dep === 0 || (D.fake && n.dep === 1) ? `${c.known ? c.known + "개 중 " + c.hit + "개" : c.all + "개"} · ${share(D, c)}` : "";
      if (n.up) { const u = n.up, w = Math.min(13, 1.8 + Math.sqrt(n.all.length) * 1.7); br += `<path d="M${n1(u.x + 5)},${n1(u.y + 8)}V${n1(n.y - 14)}Q${n1(u.x + 5)},${n1(n.y)} ${n1(u.x + 5 + Math.min(14, step * .6))},${n1(n.y)}H${n1(x + 6)}" class="${c.known && !c.hit ? "mL" : c.known ? "bL" : "xL"}" stroke-width="${n1(w)}"/>`; }
      s += `<g ${fold ? doo("fold:" + n.id, n.label + (shut ? " 펼치기" : " 접기")) : ""}><rect x="${n1(x + 8)}" y="${y + 4}" width="${n1(lw + (fold ? 26 : 10))}" height="40" rx="9" class="${n.dom || n.dep === 0 ? "cardf" : "bgf"}"/>${T(x + 14, y + 30, n.label, "b s17")}${fold ? T(x + 18 + lw, y + 30, shut ? "+" : "−", "b s17 t2") : ""}</g>`;
      if (roll) s += T(x + 14 + lw + (fold ? 28 : 14), y + 30, fit(roll, W - (x + 14 + lw + 28), 15), "t2 s15");
      list.forEach(a => { if (bx + bw > W + 6) { bx = sx; by += 46; } const w = bw - 8; s += `<g ${da(a)} ><g class="a" style="--i:${i++}"><rect x="${n1(bx)}" y="${by + 5}" width="${w}" height="${bh}" rx="9" class="${a.st === "n" ? "fn" : a.st === "x" ? "fx" : "pt0"}"/>${a.h ? `<rect x="${n1(bx)}" y="${by + 5}" width="${n1(Math.max(12, w * a.p01))}" height="${bh}" rx="9" class="q2"/>` : ""}</g>${T(bx + 8, by + 30, a.m === "DELETE" ? "DEL" : a.m, "b s14")}${T(bx + w - 7, by + 30, ptxt(a), "end s14")}</g>`; bx += bw; });
      if (!m && list.length && by === y) { const t = list.map(a => a.s).join(" · "); if (bx + tw(t, 15) + 14 < W) s += T(bx + 6, by + 30, t, "t2 s15"); }
      y = by + 52; if (!shut) n.kids.forEach(go); };
    go(this.t); el.innerHTML = svg(W, y, br + s, "주소 나무"); },
});


const seg = (name, opts, cur) => `<span class="seg" role="group">${opts.map(([k, l]) => `<button data-do="${name}:${k}" aria-pressed="${k == cur}">${esc(l)}</button>`).join("")}</span>`;
const KEY = D => `<p class="key"><span><i class="f"></i>${D.yn ? "부르는 테스트 있음" : "테스트로 확인"}</span><span><i class="n"></i>${D.yn ? "테스트 없음" : "확인 안 됨"}</span>${D.c.unk ? `<span><i class="x">?</i>측정 안 됨</span>` : ""}</p>`;
const cur = {D: null, v: null, go: null};
const paint = still => { const v = cur.v, D = cur.D, st = $(".stage"), W = Math.max(280, box.clientWidth || width() - 42), f = document.activeElement?.dataset, sel = f?.do ? `[data-do="${CSS.escape(f.do)}"]` : null; st.classList.toggle("still", !!still); $(".tools").innerHTML = v.tools(D); v.draw(st, D, W, W < 640); if (sel) $(sel)?.focus({preventScroll: true}); };
const list = d => openSheet(`<h2>${esc(d.d)}</h2><p class="mut">API ${d.l.length}개 중 ${d.c.hit}개에 테스트 있음</p>${rows(low(d.l))}`);
const act = e => { const el = e.target.closest?.("[data-do],[data-a]"); if (!el) return false; const d = el.dataset;
  if (d.do) { const [a, b] = d.do.split(":"); a === "dom" ? list(cur.D.doms[b]) : cur.v.on(a, b, cur.D); } else cur.go(cur.D.apis[d.a]); return true; };
const mount = (b, D, id, go) => { box = b; cur.D = D; cur.go = go; const v = cur.v = V[id]; v.reset?.(D); const [h, l] = v.head(D), c = D.c;
  b.innerHTML = `<h2 style="margin-top:18px">${esc(h)}</h2><p class="lead">${esc(l)}</p><div class="tools"></div>${v.key === false && !D.yn ? "" : KEY(D)}<div class="stage"></div><p class="sum"><b>API ${c.known}개 중 ${c.hit}개</b>에 테스트가 있어요.${D.yn ? "" : ` 응답은 ${c.n}가지 중 ${c.h}가지(${c.pct}%)를 확인했어요.`}${c.unk ? ` 측정 안 된 ${c.unk}개는 뺐어요.` : ""} ${esc(D.note)}${D.yn && !c.hit ? " 이 저장소에는 커밋된 테스트 코드가 없어요." : ""}</p>`; paint();
  if (!b.dataset.on) { b.dataset.on = 1; b.addEventListener("click", act); b.addEventListener("keydown", e => { if ((e.key === "Enter" || e.key === " ") && e.target.ownerSVGElement && act(e)) e.preventDefault(); });
    b.addEventListener("pointermove", e => { if (e.pointerType !== "mouse") return; const el = e.target.closest?.("[data-a]"); if (!el) return hideTip(); const a = cur.D.apis[el.dataset.a]; tipAt(`${esc(a.s)} · ${a.st === "x" ? "측정 안 됨" : a.yn ? (a.h ? `테스트 ${a.nt}개` : "테스트 없음") : a.st === "n" ? "확인한 응답 없음" : `응답 ${a.n}가지 중 ${a.h}가지`}<small>${a.m} ${esc(a.p)}</small>`, e.clientX, e.clientY); }); b.addEventListener("pointerleave", hideTip); }
  const sh = document.querySelector("#sheet"); sh.onclick = e => { const el = e.target.closest?.("[data-a]"); if (el) { closeSheet(); cur.go(cur.D.apis[el.dataset.a]); } }; };
return {prep, mount};
})();
