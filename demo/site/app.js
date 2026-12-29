// 공통: 기간, 상태 계산, 검색, 주소(#)에 따른 화면 이동, 첫 페이지, 트리맵.
// 주소: #home  #t-<분류>  #p-<과제>[--trend|--api[-factor[-gen][-gate|-petal]]|--quality|--map[-ripple|-rank|-fill|-d-<도메인>|-r<규칙>]]  #f-<과제>-<API 번호>[-gen][-line|-gate|-petal|-mix]
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const n1 = x => Math.round(x * 10) / 10, nf = x => Number(x).toLocaleString("ko-KR");
const GH = "https://github.com/baekchangjoon/";
const PJ = TD.projects, byName = Object.fromEntries(PJ.map(p => [p.n, p])), TAGN = Object.fromEntries(TD.tags);

/* ---------- 시간 ---------- */
const kst = t => new Date((t + 32400) * 1000);
const day = t => { const d = kst(t); return `${d.getUTCFullYear() === 2026 ? "" : d.getUTCFullYear() + "년 "}${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일`; };
const daytime = t => { const d = kst(t); return `${day(t)} ${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")}`; };
const md = t => { const d = kst(t); return `${d.getUTCMonth() + 1}/${d.getUTCDate()}`; };
const iso = t => kst(t).toISOString().slice(0, 10);
const Period = {k: "all", a: -Infinity, b: Infinity,
  set(k, a, b) { this.k = k; this.a = k === "1d" ? TD.asof - 86400 : k === "7d" ? TD.asof - 7 * 86400 : k === "range" ? Date.parse(a + "T00:00:00+09:00") / 1000 : -Infinity; this.b = k === "range" ? Date.parse(b + "T00:00:00+09:00") / 1000 + 86400 : Infinity; },
  has(t) { return t >= this.a && t < this.b; },
  get words() { return this.k === "all" ? "모은 기록 전체" : this.k === "range" ? `${day(this.a)}부터 ${day(this.b - 86400)}까지` : `${daytime(this.a)} 이후`; }};
const inP = l => (l || []).filter(x => Period.has(Array.isArray(x) ? x[0] : x.t));

/* ---------- 과제 상태: 칸 하나에 무엇을 보일지 ---------- */
const KINDS = [["unit", "Unit", "U"], ["api", "API", "A"], ["e2e", "E2E", "E"], ["sonar", "Sonar", "S"]];
const lastOf = (l, f) => { for (let i = l.length - 1; i >= 0; i--) if (f(l[i])) return l[i]; return null; };
// 종류 하나의 최신 값. 통과 여부, 건수, 라인, 브랜치는 각각 값이 있는 가장 최근 기록에서 가져온다.
const pick = (p, k) => { const all = p.res[k] || [], l = inP(all); return {all, l, s: lastOf(l, e => e.s !== null), n: lastOf(l, e => e.n !== null && e.u) || lastOf(l, e => e.n !== null), li: lastOf(l, e => e.l != null && e.cu) || lastOf(l, e => e.l != null), br: lastOf(l, e => e.b != null && e.bu) || lastOf(l, e => e.b != null)}; };
// 실행 리포트가 없는 결과(문서에만 적힌 값)는 통과나 실패로 세지 않고 doc으로 둔다.
const kindState = x => { const e = lastOf(x.l, e => e.s !== null && e.u); return e ? (e.s ? "ok" : "bad") : x.l.some(e => e.doc) ? "doc" : x.all.length ? "old" : "no"; };
const runU = (p, r) => `${GH}${p.n}/actions/runs/${r[3]}`;
// 워크플로마다 마지막 실행을 본다. BuildFailed는 GitHub이 워크플로 파일을 못 읽었을 때 붙는 임시 이름이라 뺀다.
const ciBad = p => { const m = {}; inP(p.runs).forEach(r => { if (r[2] < 2 && p.wf[r[1]] !== "BuildFailed") m[r[1]] = r; }); return Object.values(m).filter(r => !r[2]); };
// Sonar 게이트: 과제 전체를 잰 값이 있으면 그것, 없으면 가장 최근 PR에서 바뀐 코드를 잰 게이트.
const sonarOf = p => p.sonar && Period.has(p.sonar.t) ? p.sonar : inP(p.sn).at(-1) || null;
const STATE = new Map();
const state = p => { if (STATE.has(p)) return STATE.get(p);
  const ks = {}, any = {};
  KINDS.forEach(([k]) => { if (k === "sonar") { const s = sonarOf(p); any.sonar = !!(p.sonar || p.sn.length || p.sr.length); ks.sonar = s ? (s.g ? "ok" : "bad") : inP(p.sr).some(r => r[1]) ? "ran" : any.sonar ? "old" : "no"; }
    else { const x = pick(p, k), h = x.all.some(e => e.s !== null); any[k] = h; ks[k] = kindState(x); } });
  const runs = inP(p.runs), bad = KINDS.filter(([k]) => ks[k] === "bad").map(k => k[1]), ci = ciBad(p);
  if (ci.length && !["unit", "api", "e2e"].some(k => ks[k] === "bad")) bad.push("CI");
  const okl = KINDS.filter(([k]) => ks[k] === "ok").map(k => k[1]), ran = okl.length || bad.length || runs.some(r => r[2] < 2);
  const ever = p.runs.length || Object.values(any).some(Boolean);
  const st = bad.length ? "bad" : ran ? "ok" : ever ? "old" : "no";
  const txt = bad.length ? `${bad[0]} 실패` : ran ? (okl.length ? `${okl[0]} 통과` : "CI 통과") : ever ? "기간 내 실행 없음" : "기록 없음";
  const more = bad.length > 1 ? bad.length - 1 : 0, ts = [...runs.map(r => r[0]), ...KINDS.slice(0, 3).flatMap(([k]) => inP(p.res[k]).map(e => e.t)), ...(sonarOf(p) ? [sonarOf(p).t] : [])];
  const o = {st, txt, more, bad, ks, last: ts.length ? Math.max(...ts) : null, runs}; STATE.set(p, o); return o; };
const RANK = {bad: 0, ok: 1, old: 2, no: 3}, order = l => [...l].sort((a, b) => RANK[state(a).st] - RANK[state(b).st] || state(b).bad.length - state(a).bad.length || (state(b).last || 0) - (state(a).last || 0) || a.n.localeCompare(b.n));
const WORD = {ok: "통과", bad: "실패", doc: "문서에만 있음", ran: "분석만 돎, 값 없음", old: "기간 내 실행 없음", no: "기록 없음"};
const kmark = (k, s) => `<span class="k ${s}" title="${k[1]} ${WORD[s]}">${k[2]}</span>`;
const kmarks = p => `<span class="ks" aria-hidden="true">${KINDS.map(k => kmark(k, state(p).ks[k[0]])).join("")}</span>`;
const badge = s => `<span class="st ${s}">${s === "ok" ? "✓ " : s === "bad" ? "✕ " : ""}${WORD[s]}</span>`;
const LEG = `<p class="legend"><span><i class="k ok">✓</i>통과</span><span><i class="k bad">✕</i>실패</span><span><i class="k old">–</i>이 기간에 실행 없음</span><span><i class="k doc">≡</i>문서에만 있음</span><span><i class="k ran">·</i>분석만 돎</span><span><i class="k no">–</i>기록 없음</span><span>U Unit · A API · E E2E · S Sonar</span></p>`;
// 숫자의 링크는 그 값이 나온 실행이나 리포트로만 건다. 없으면 링크 없이 숫자만 두고, 문서는 docs()로 출처라고 적어 보여 준다.
const num = (v, u, tip) => u ? `<a class="num" href="${esc(u)}" target="_blank" rel="noopener"${tip ? ` title="${esc(tip)}"` : ""}>${v}</a>` : `<span class="num norep" title="실행 리포트가 없는 값이에요">${v}</span>`;
const docs = l => l.map(([n, u]) => `<a class="srcdoc" href="${esc(u)}" target="_blank" rel="noopener">${esc(n)} ↗</a>`).join(", ");
const pctOf = (a, b) => !b ? 0 : a === b ? 100 : Math.min(99.9, Math.round(1000 * a / b) / 10), pc = x => `${n1(x)}%`;

/* ---------- 과제 목록: 첫 페이지 아래와 트리맵 아래가 같이 쓴다 ---------- */
const HEADS = `<div class="row th" aria-hidden="true"><div>과제</div><div>Unit</div><div>API</div><div>E2E</div><div>Sonar</div><div>CI 통과율</div><div class="dt">최근 실행</div></div>`;
const rowOf = p => { const S = state(p);
  const kind = k => { const x = pick(p, k), s = S.ks[k]; return s === "no" || s === "old" ? `<div class="v none"><i>${KINDS.find(q => q[0] === k)[1]}</i>${s === "old" ? "실행 없음" : "–"}</div>` : `<div class="v"><i>${KINDS.find(q => q[0] === k)[1]}</i><span class="k ${s}" title="${WORD[s]}">${s === "ok" ? "✓" : s === "bad" ? "✕" : "≡"}</span>${x.n ? num(`${x.n.p}/${x.n.n}`, x.n.u, `${x.n.m === "작업" ? "CI 작업 수" : "테스트 수"}, ${daytime(x.n.t)}`) : ""}</div>`; };
  const r = S.runs.filter(r => r[2] < 2), ok = r.filter(r => r[2]).length;
  return `<div class="row" data-p="${p.n}"><div class="who"><a href="#p-${p.n}">${esc(p.n)}</a><small title="${esc(p.d)}">${esc(p.d || "설명 없음")}</small></div>${kind("unit")}${kind("api")}${kind("e2e")}<div class="v${S.ks.sonar === "no" || S.ks.sonar === "old" ? " none" : ""}"><i>Sonar</i>${S.ks.sonar === "ok" || S.ks.sonar === "bad" ? `<span class="k ${S.ks.sonar}">${S.ks.sonar === "ok" ? "✓" : "✕"}</span>${num(S.ks.sonar === "ok" ? "통과" : "실패", sonarOf(p).u, `${sonarOf(p).pr ? `PR #${sonarOf(p).pr}의 New code, ` : ""}${day(sonarOf(p).t)}`)}` : S.ks.sonar === "ran" ? `<span class="k ran">·</span>${num("분석함", inP(p.sr).at(-1)[2], `값 없음, ${daytime(inP(p.sr).at(-1)[0])}`)}` : S.ks.sonar === "old" ? "실행 없음" : "–"}</div><div class="v${r.length ? "" : " none"}"><i>CI 통과율</i>${r.length ? num(pc(pctOf(ok, r.length)), `${GH}${p.n}/actions`, `${r.length}번 중 ${ok}번 통과`) : "–"}</div><div class="dt">${S.last ? md(S.last) : "–"}</div></div>`; };
const group = (t, l) => { const L = order(l), c = q => L.filter(p => state(p).st === q).length; return `<section class="grp" id="g-${t}" tabindex="-1" aria-label="${esc(TAGN[t])} 과제"><h3>${esc(TAGN[t])}<span>${L.length}개${c("bad") ? ` · 실패 ${c("bad")}` : ""}</span></h3>${HEADS}${L.map(rowOf).join("")}</section>`; };

/* ---------- 검색 ---------- */
const Find = {q: "", ix: null,
  build() { const L = [];
    PJ.forEach(p => { L.push(["과제", p.n, p.d, `#p-${p.n}`, p.n]);
      p.api?.apis.forEach((a, i) => { L.push(["API", `${a.m} ${a.p}`, `${p.n} · ${a.s}`, `#f-${p.n}-${i}`, p.n]); a.T?.forEach(t => L.push(["테스트", t.n, `${p.n} · ${a.m} ${a.p}`, t.u, p.n])); });
      p.api?.tests?.forEach(t => L.push(["테스트", t.n, `${p.n} · 블랙박스 테스트`, t.u, p.n]));
      p.hot?.l.forEach(h => L.push(["Hotspot", h[0], `${p.n} · 점수 ${h[1]}`, h[2], p.n]));
      FactorTab.sets(p).forEach(s => FactorTab.list(p, s).forEach(E => { const i = apiIndex(p, E); if (i < 0) return; E.factors.forEach(f => L.push(["팩터", f.label, `${p.n} · ${E.id} · ${s.name}`, `#${FactorTab.at(p, i, s)}`, p.n])); if (!s.list) E.tests.forEach(t => L.push(["테스트", t.n, `${p.n} · 생성된 테스트`, t.u, p.n])); })); });
    CoverMap.names().forEach(n => { const D = CoverMap.get(n); D.areas.forEach(a => L.push(["도메인", a.ko, `${n} · 업무 규칙 ${a.l.length}개`, `#p-${n}--map-d-${a.n}`, n])); D.rules.forEach(r => L.push(["규칙", r.ko, `${n} · ${D.ko[r.a]} 도메인의 업무 규칙`, `#p-${n}--map-r${r.i}`, n])); });
    const seen = new Set(); this.ix = L.filter(x => { const k = x[0] + x[1] + x[3]; return !seen.has(k) && seen.add(k); }).map(x => [...x, (x[1] + " " + x[2]).toLowerCase()]); },
  run(q) { const w = q.toLowerCase().split(/\s+/).filter(Boolean); const at = x => x[1].toLowerCase() === q.toLowerCase() ? 0 : x[1].toLowerCase().startsWith(w[0]) ? 1 : 2; return w.length ? this.ix.filter(x => w.every(v => x[5].includes(v))).sort((a, b) => at(a) - at(b)) : []; },
  hit(p) { return !this.q || (p.n + " " + p.d).toLowerCase().includes(this.q.toLowerCase()); },
  show() { const b = $("#hits"), q = this.q; if (!q) { b.hidden = true; $("#q").setAttribute("aria-expanded", "false"); return; }
    const l = this.run(q), g = {}; l.forEach(x => (g[x[0]] ??= []).push(x));
    b.innerHTML = l.length ? ["과제", "API", "도메인", "규칙", "팩터", "테스트", "Hotspot"].filter(k => g[k]).map(k => `<h3>${k} ${nf(g[k].length)}개${g[k].length > 5 ? " 중 5개" : ""}</h3>` + g[k].slice(0, 5).map(x => { const out = !x[3].startsWith("#"); return `<a href="${esc(x[3])}"${out ? ' target="_blank" rel="noopener"' : ""}>${esc(x[1])}${out ? " ↗" : ""}<small>${esc(x[2])}</small></a>`; }).join("")).join("") : `<p>'${esc(q)}'에 맞는 과제, API, 규칙, 팩터, 테스트가 없어요.</p>`;
    b.hidden = false; $("#q").setAttribute("aria-expanded", "true"); },
  dim() { $$("[data-p]").forEach(e => e.classList.toggle("dim", !this.hit(byName[e.dataset.p]))); }};
const apiIndex = (p, E) => { const l = p.api?.apis || [], [m, ...r] = E.id.split(" "), u = r.join(" "); return l.findIndex(a => a.m === m && a.p === u); };

/* ---------- 첫 페이지 ---------- */
const cell = (p, i) => { const S = state(p); return `<a class="cell ${S.st}" href="#p-${p.n}" data-p="${p.n}" style="--i:${i}" aria-label="${esc(`${p.n}, ${S.txt}${S.more ? ` 외 ${S.more}가지` : ""}`)}"><span class="nm">${esc(p.n)}</span><b>${S.st === "bad" ? "✕ " : S.st === "ok" ? "✓ " : ""}${S.txt}${S.more ? ` <span class="sm">+${S.more}</span>` : ""}</b>${kmarks(p)}</a>`; };
const Home = {title: "품질 현황", crumb: "",
  draw() { let i = 0; const c = q => PJ.filter(p => state(p).st === q).length;
    return `<h1>품질 현황</h1><p class="totals"><span class="bad">실패 <b>${c("bad")}</b></span><span>통과 <b>${c("ok")}</b></span><span>이 기간에 실행 없음 <b>${c("old")}</b></span><span>기록 없음 <b>${c("no")}</b></span></p>
<p class="lead">칸 하나가 과제이고, 가장 최근 테스트 결과가 적혀 있어요. 칸을 누르면 과제 상세로 가고, 분류의 빈 곳을 누르면 아래 목록으로 내려가요.</p>${LEG}
<div class="wall">${TD.tags.map(([t, n]) => { const l = order(PJ.filter(p => p.tag === t)), b = l.filter(p => state(p).st === "bad").length; return `<section class="cat" data-cat="${t}" aria-label="${esc(n)}"><header><button class="lnk" data-cat="${t}" aria-label="${esc(n)} 목록으로 내려가기">${esc(n)}</button><span>${l.length}개</span>${b ? `<span class="bad">실패 ${b}</span>` : ""}<a class="btn" href="#t-${t}">트리맵 ›</a></header><div class="cells">${l.map(p => cell(p, i++)).join("")}</div></section>`; }).join("")}</div>
<section id="now"><h2>지금 대시보드</h2><p class="lead">숫자를 누르면 결과 리포트로, 과제를 누르면 상세로 가요.</p>${TD.tags.map(([t]) => group(t, PJ.filter(p => p.tag === t))).join("")}</section>`; },
  focus(t) { const g = $("#g-" + t); $$(".grp.on").forEach(e => e.classList.remove("on")); g.classList.add("on"); g.scrollIntoView({block: "start", behavior: calm() ? "auto" : "smooth"}); g.focus({preventScroll: true}); }};
const calm = () => !!matchMedia?.("(prefers-reduced-motion:reduce)").matches;

/* ---------- 트리맵 ---------- */
const squarify = (l, x, y, w, h) => { const out = [], tot = l.reduce((s, q) => s + q.v, 0); if (!tot) return out; const k = w * h / tot; let r = [...l].sort((a, b) => b.v - a.v);
  while (r.length) { const side = Math.min(w, h), worst = t => { const s = t.reduce((a, q) => a + q.v * k, 0), z = s / side; return Math.max(...t.map(q => Math.max(q.v * k / z / z, z * z / (q.v * k)))); }; let t = [r[0]], i = 1; while (i < r.length && worst([...t, r[i]]) <= worst(t)) t.push(r[i++]);
    const s = t.reduce((a, q) => a + q.v * k, 0), z = s / side; let o = 0; t.forEach(q => { const d = q.v * k / z; out.push(w >= h ? {q, x, y: y + o, w: z, h: d} : {q, x: x + o, y, w: d, h: z}); o += d; }); if (w >= h) { x += z; w -= z; } else { y += z; h -= z; } r = r.slice(i); }
  return out; };
const Tree = {title: "트리맵",
  get crumb() { return `<b>트리맵</b>`; },
  draw() { const t = this.t, l = PJ.filter(p => t === "all" || p.tag === t);
    return `<h1>${t === "all" ? "전체 과제" : esc(TAGN[t])} 트리맵</h1><p class="lead">칸 크기는 코드 줄 수, 색은 가장 최근 테스트 결과예요. 아주 작은 과제는 누를 수 있게 크기를 키웠어요.</p>
<nav class="tabs" aria-label="분류">${[["all", "전체"], ...TD.tags].map(([k, n]) => `<a href="#t-${k}"${k === t ? ' aria-current="page"' : ""}>${esc(n)}</a>`).join("")}</nav>${LEG}<div class="map" id="map"></div>
<section style="margin-top:34px"><h2>과제 ${l.length}개</h2>${(t === "all" ? TD.tags.map(x => x[0]) : [t]).map(k => group(k, l.filter(p => p.tag === k))).join("")}</section>`; },
  after() { const el = $("#map"), t = this.t, l = PJ.filter(p => t === "all" || p.tag === t), W = el.clientWidth || width(), m = W < 640, H = m ? (t === "all" ? 1500 : Math.max(420, l.length * 62)) : t === "all" ? 760 : 520, tot = l.reduce((s, p) => s + p.loc, 0) || 1, floor = tot * (m ? .022 : t === "all" ? .011 : .014); let i = 0;
    // 칸에 들어가는 만큼만 쓴다: 전체 이름, 앞부분을 줄인 이름, 이름 없음 순서.
    const lines = (s, z, w) => { let n = 1, x = 0; s.split(/(?<=-)/).forEach(q => { const l = q.length * z * .6; if (x + l > w && x) { n++; x = 0; } n += Math.floor(l / w); x = (x + l) % w; }); return n; };
    const box = c => { const p = c.q.p, S = state(p), w = c.w - 4, h = c.h - 4, z = w > 210 && h > 90 ? 18 : w > 120 ? 16 : 14, sh = p.n.replace(/^(tainted-spring|test|spring)-/, "…\u2060"), ok = (s, z, cut) => (cut ? w > 62 : s.replace(/^…\u2060/, "").split("-").every(q => q.length * z * .56 < w - 20)) && lines(s, z, w - 20) * z * 1.3 + 14 < h;
      const [nm, fz] = [[p.n, z], [p.n, 14], [sh, 14], [sh, 14, 1], [sh, 13, 1]].find(q => ok(...q)) || ["", 0], left = h - 16 - (nm ? lines(nm, fz, w - 20) * fz * 1.3 : 0), t = S.txt + (S.more ? ` +${S.more}` : "");
      return `<a href="#p-${p.n}" data-p="${p.n}" class="${S.st}${nm ? "" : " tiny"}" style="left:${n1(c.x + 2)}px;top:${n1(c.y + 2)}px;width:${n1(w)}px;height:${n1(h)}px;animation-delay:${i++ * 10}ms" data-tip="${esc(`${p.n}|${t}|코드 ${nf(p.loc)}줄`)}" aria-label="${esc(`${p.n}, ${nf(p.loc)}줄, ${t}`)}">${nm ? `<span style="font-size:${fz}px">${esc(nm)}</span>${left > 22 && w > 96 ? `<b>${t}</b>` : ""}${left > 44 && w > 90 ? `<small>${nf(p.loc)}줄</small>` : ""}` : ""}</a>`; };
    const val = p => ({p, v: Math.max(p.loc, floor)});
    el.style.height = H + "px";
    el.innerHTML = t === "all" ? squarify(TD.tags.map(([k, n]) => ({k, n, l: l.filter(p => p.tag === k).map(val)})).map(g => ({...g, v: g.l.reduce((s, q) => s + q.v, 0)})), 0, 0, W, H).map(c => `<div style="left:${n1(c.x + 4)}px;top:${n1(c.y + 3)}px;width:${n1(c.w - 8)}px;height:26px;font-weight:700;white-space:nowrap;text-overflow:ellipsis">${esc(c.q.n)}</div>` + squarify(c.q.l, c.x, c.y + 28, c.w, c.h - 30).map(box).join("")).join("") : squarify(l.map(val), 0, 0, W, H).map(box).join(""); }};

/* ---------- 화면 이동 ---------- */
const width = () => { const m = $("#page"), s = m && getComputedStyle(m); return Math.round((m?.clientWidth || Math.min(1240, innerWidth)) - (parseFloat(s?.paddingLeft) || 0) - (parseFloat(s?.paddingRight) || 0)); };
const Nav = {cur: null, w: 0, pos: {}, key: "",
  match() { const h = decodeURIComponent(location.hash.slice(1)); let m;
    if (m = /^t-(.+)$/.exec(h)) if (m[1] === "all" || TAGN[m[1]]) { Tree.t = m[1]; return Tree; }
    if (m = /^p-(.+?)(?:--(trend|api|quality|map)(?:-([\w-]+))?)?$/.exec(h)) if (byName[m[1]] && (!m[3] || m[2] === "map" || (m[2] === "api" && byName[m[1]].api && FactorTab.SUB.test(m[3])))) { Detail.set(byName[m[1]], m[2] || "glance", m[3]); return Detail; }
    if (m = /^f-(.+)-(\d+)(?:-(gen))?(?:-(line|gate|petal|mix))?$/.exec(h)) { const p = byName[m[1]]; if (p?.api?.apis[m[2]] || (p && !p.api && TD.shop.apis[m[2]] && (Sample.on = true))) { FactorPage.set(p, +m[2], m[4], m[3]); return FactorPage; } }
    return Home; },
  go() { FactorViews.stop(); closeSheet(); hideTip(); $("#hits").hidden = true; $("#days").hidden = true; const old = this.key; if (old) this.pos[old] = scrollY; this.key = location.hash || "#home"; this.cur = this.match(); this.paint();
    const back = this.pop; this.pop = false; const same = this.cur.keep?.(old, this.key); if (back) scrollTo(0, this.pos[this.key] || 0); else if (!same) scrollTo(0, 0); else { const t = $$(".tabs").at(-1), y = t ? t.getBoundingClientRect().top + scrollY - 96 : 0; if (scrollY > y) scrollTo(0, y); } },
  paint(still) { const v = this.cur; STATE.clear(); this.w = innerWidth; const m = $("#page"); m.classList.toggle("still", !!still); m.innerHTML = v.draw(); v.after?.(); document.title = v.title === "품질 현황" ? "품질 대시보드 데모구성 v1" : `${v.title} · 품질 대시보드`;
    $("#crumb").innerHTML = `<a class="brand" href="#home">품질 현황</a>${v.crumb ? `<span aria-hidden="true">›</span>${v.crumb}` : ""}`;
    $("#when .wrap").textContent = `보는 기간: ${Period.words}. 결과는 ${daytime(TD.asof)}에 모았고, 최근 1일과 1주일도 그때부터 거꾸로 세요.`;
    $$("#per [data-per]").forEach(b => b.setAttribute("aria-pressed", b.dataset.per === Period.k)); Find.dim(); }};
const closeSheet = () => { const s = $("#sheet"); if (s) s.hidden = true; };
const openSheet = h => { const b = $("#sheet"); b.innerHTML = `<button class="x" data-close aria-label="닫기">✕</button>${h}`; b.hidden = false; b.scrollTop = 0; };
const hideTip = () => { $("#tip").style.opacity = 0; };
const tipAt = (html, x, y) => { const t = $("#tip"); t.innerHTML = html; const w = t.offsetWidth, h = t.offsetHeight; t.style.opacity = 1; t.style.left = Math.max(8, Math.min(innerWidth - w - 8, x + 14)) + "px"; t.style.top = (y + h + 26 > innerHeight ? y - h - 12 : y + 18) + "px"; };
const askAll = `<button class="btn" data-per="all">전체 기간으로 보기</button>`;

const boot = () => {
  Find.build();
  $("#d1").min = $("#d2").min = "2026-01-01"; $("#d1").max = $("#d2").max = iso(TD.asof); $("#d1").value = iso(TD.asof - 30 * 86400); $("#d2").value = iso(TD.asof);
  history.scrollRestoration = "manual";
  addEventListener("popstate", () => { Nav.pop = true; });
  addEventListener("hashchange", () => Nav.go());
  let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (innerWidth !== Nav.w) Nav.paint(true); }, 150); });
  document.addEventListener("click", e => { const t = e.target, on = s => t.closest?.(s); if (on("a[href]")) Nav.pop = false;
    if (!on("#find")) $("#hits").hidden = true; if (!on("#per")) $("#days").hidden = true;
    if (on("[data-close]")) return closeSheet();
    const per = on("[data-per]"); if (per) { const k = per.dataset.per; if (k === "range") { $("#days").hidden = !$("#days").hidden; return; } $("#days").hidden = true; Period.set(k); return Nav.paint(true); }
    if (on("#apply")) { let a = $("#d1").value, b = $("#d2").value; if (!a || !b) { $("#dmsg").textContent = "시작과 끝 날짜를 모두 골라 주세요."; return; } if (a > b) [a, b] = [b, a]; $("#d1").value = a; $("#d2").value = b; $("#dmsg").textContent = "한국 시간 기준이에요."; Period.set("range", a, b); $("#days").hidden = true; return Nav.paint(true); }
    if (on("a,button,select,input,summary,label,[data-do],[data-a],[data-v],[data-t]")) { const c = on("button[data-cat]"); if (c) Home.focus(c.dataset.cat); return; }
    const row = on(".row[data-p]"); if (row) { location.hash = "#p-" + row.dataset.p; return; }
    const cat = on(".cat"); if (cat) Home.focus(cat.dataset.cat); });
  $("#q").addEventListener("input", e => { Find.q = e.target.value.trim(); Find.show(); Find.dim(); });
  $("#q").addEventListener("focus", () => Find.show());
  $("#q").addEventListener("keydown", e => { if (e.key === "Enter") { const a = $("#hits a"); if (a && Find.q) { if (a.getAttribute("href").startsWith("#")) location.hash = a.getAttribute("href"); else a.click(); } } if (e.key === "ArrowDown") { e.preventDefault(); $("#hits a")?.focus(); } });
  $("#hits").addEventListener("click", e => { if (e.target.closest("a")) $("#hits").hidden = true; });
  document.addEventListener("keydown", e => { if (e.key === "Escape") { closeSheet(); $("#hits").hidden = true; $("#days").hidden = true; hideTip(); } });
  document.addEventListener("pointermove", e => { if (e.pointerType !== "mouse") return; const el = e.target.closest?.("[data-tip]"); el ? tipAt(el.dataset.tip.split("|").map((s, i) => i ? `<small>${esc(s)}</small>` : esc(s)).join(""), e.clientX, e.clientY) : e.target.closest?.("[data-a],[data-v],[data-t]") || hideTip(); });
  document.addEventListener("focusin", e => { const el = e.target.closest?.("[data-tip]"); if (el && el.matches(":focus-visible")) { const r = el.getBoundingClientRect(); tipAt(el.dataset.tip.split("|").map((s, i) => i ? `<small>${esc(s)}</small>` : esc(s)).join(""), r.right, r.bottom); } });
  Nav.go();
};
