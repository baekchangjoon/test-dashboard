// 커버리지맵: 업무 규칙을 테스트가 얼마나 지키는지 도메인 관계 위에 그린다. 도메인 그래프, 파급 물결, 우선순위, 직접 채우기.
// 데이터는 cover-data.js의 COVER. 규칙은 data-r="번호", 그 밖의 누를 것은 data-cm="이름:값"을 갖는다. 더해 본 규칙은 D.add에 있고 네 화면이 함께 쓴다.
const CoverMap = (() => {
const G = {S: "f", Ss: "f", T: "s", Ts: "s", F: "w", N: "n", X: "n"};
const GN = {f: "테스트가 지킴", s: "상태 코드만 확인", w: "지나갔지만 확인 없음", n: "테스트 없음"};
const RAW = {S: "satisfied", Ss: "satisfied (static)", T: "status-only", Ts: "status-only (static)", F: "fired-unasserted", N: "not-fired", X: "no-test"};
const TODO = {a: ["확인 한 줄 더하기", "테스트가 이미 규칙에 걸려요. 응답 문구를 확인하는 줄만 더하면 돼요."], c: ["테스트 고치기", "테스트가 이 규칙을 제대로 겨누지 않아요. 어긋난 값을 보내고 결과를 확인하도록 고쳐요."], n: ["새 테스트 쓰기", "이 규칙에 걸리는 테스트가 없어요."], d: ["응답부터 고치기", "다른 규칙과 응답이 똑같아요. 응답에 문구나 코드를 넣어야 테스트로 구분돼요."]};
const WHY = {c: "클래스 이름이 같아서", f: "그 도메인 값에 붙은 제약이라서", n: "이어지는 도메인이 없어 패키지로 묶음", r: "조건이 그 도메인의 저장소나 메서드를 불러서", v: "조건이 그 도메인의 값을 읽어서", m: "같은 메서드가 그 도메인을 써서"};
const DIST = {status: "상태 코드만 봐도 구분됨", token: "응답 문구까지 봐야 구분됨", no: "응답이 같아 구분 안 됨", unknown: "도구가 판단하지 못함"};
const pct = (a, b) => b ? Math.round(100 * a / b) : 0, base = f => f.split("/").pop(), fko = k => COVER.names[k] || k;
const josa = (w, a, b) => w + ((w.charCodeAt(w.length - 1) - 0xAC00) % 28 ? a : b);
// 과제의 데이터에 규칙 상태와 관계를 붙인다. 한 번만 한다.
const get = n => { const D = COVER.projects[n]; if (!D || D.add) return D || null;
  D.add = new Set(); D.ko = Object.fromEntries(D.areas.map(a => [a.n, a.ko]));
  D.rules.forEach((r, i) => { r.i = i; r.g = G[r.v]; r.st = r.v.endsWith("s"); r.todo = r.g === "f" ? "" : r.v === "T" ? "a" : r.v === "Ts" || r.v === "F" ? "c" : r.d === "no" ? "d" : "n"; r.keys = [...new Set(r.c.map(c => c.split(".")[1]))]; });
  D.areas.forEach(a => { a.l = D.rules.filter(r => r.a === a.n); a.quiet = D.quiet.filter(q => q[1] === a.n).map(q => q[0]); });
  // 관계마다 두 도메인을 함께 쓰는 규칙을 붙인다
  D.links = D.rel.map(([a, b, ko], i) => ({i, a, b, ko, l: D.rules.filter(r => r.a === a && r.u.includes(b) || r.a === b && r.u.includes(a))}));
  return D; };
const ok = (D, r) => r.g === "f" || D.add.has(r.i);
const sum = (D, l) => ({n: l.length, sure: l.filter(r => r.g === "f" && !r.st).length, est: l.filter(r => r.g === "f" && r.st).length, add: l.filter(r => r.g !== "f" && D.add.has(r.i)).length, get f() { return this.sure + this.est + this.add; }});
const url = (D, f, l) => D.repo ? `https://github.com/${D.repo}/blob/${D.sha}/${f}${l ? "#L" + l : ""}` : "";
const ext = (u, s) => u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${s}</a>` : s;
const tw = (s, z = 16) => [...String(s)].reduce((a, c) => a + (c.charCodeAt(0) > 0x2e80 ? .92 : /[ .,'·()\-:;|il\/]/.test(c) ? .36 : /[A-Z0-9_→%]/.test(c) ? .68 : .58), 0) * z;
// 줄이지 않고 줄만 나눈다. 띄어쓰기에서 먼저, 주소는 / 앞에서 나눈다.
const wrap = (s, w, z) => { const o = [""]; for (const t of String(s).split(/(?= )|(?<=.)(?=\/)/)) { const k = o.length - 1; if (!o[k] || tw(o[k] + t, z) <= w) o[k] += t; else o.push(t.trimStart()); } return o; };
const T = (x, y, s, c = "", more = "") => `<text x="${n1(x)}" y="${n1(y)}" class="${c}" ${more}>${esc(s)}</text>`;
const svg = (w, h, s, l, c = "") => `<svg class="${c}" width="${n1(w)}" height="${n1(h)}" viewBox="0 0 ${n1(w)} ${n1(h)}" role="group" aria-label="${esc(l)}">${s}</svg>`;
const say = (D, r) => `${r.ko}, ${D.add.has(r.i) ? "더해 봄" : GN[r.g] + (r.st ? ", 추정" : "")}`;
const seg = (name, o, cur) => `<span class="seg" role="group">${o.map(([k, l]) => `<button data-cm="${name}:${k}" aria-pressed="${k == cur}">${esc(l)}</button>`).join("")}</span>`;
// 규칙 점. 파랑 꽉 참 = 지킴, 반 = 상태 코드만, 빈 파랑 = 지나감, 빈 주황 = 없음, 더하기 = 더해 봄. 가운데 작은 점 = 추정
const face = (g, st, x, y, r, add) => { const q = r - 1.25, c = (k, z = q) => `<circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(z)}" class="${k}"/>`, p = Math.max(3, r * .36);
  if (add) return c("m fh eu") + `<path d="M${n1(x - p)},${n1(y)}h${n1(2 * p)}M${n1(x)},${n1(y - p)}v${n1(2 * p)}" class="no eu"/>`;
  return (g === "f" ? c("m fu", r) : g === "s" ? c("fh") + `<path d="M${n1(x)},${n1(y - q)}A${n1(q)},${n1(q)} 0 0 0 ${n1(x)},${n1(y + q)}Z" class="fu"/>` + c("m no eu") : g === "w" ? c("m fb eu") : c("m fq em")) + (st ? c("fb", Math.max(2.2, r * .3)) : ""); };
const dot = (g, st, R = 13, add) => `<svg width="${R * 2}" height="${R * 2}" aria-hidden="true">${face(g, st, R, R, R, add)}</svg>`;
const rdot = (D, r, R) => dot(r.g, r.st, R, D.add.has(r.i));
const ORD = {f: 0, s: 1, w: 2, n: 3}, bad1st = l => [...l].sort((a, b) => ORD[b.g] - ORD[a.g] || a.i - b.i), good1st = l => [...l].sort((a, b) => ORD[a.g] - ORD[b.g] || a.st - b.st || a.i - b.i);
const rows = (D, l) => `<ul class="crows">${l.map(r => `<li><button data-r="${r.i}">${rdot(D, r, 12)}<span>${esc(r.ko)}</span><span>${r.s}</span></button></li>`).join("")}</ul>`;
const KEYDOT = D => { const h = g => D.rules.some(r => r.g === g && !D.add.has(r.i)); return ["f", "s", "w", "n"].filter(h).map(g => `<span>${dot(g, 0, 10)}${GN[g]}</span>`).join("") + (D.rules.some(r => r.st) ? `<span>${dot("f", 1, 10)}가운데 점: 추정</span>` : "") + (D.add.size ? `<span>${dot("n", 0, 10, 1)}더해 봄</span>` : ""); };
const rnd = s => () => ((s = Math.imul(s ^ s >>> 15, 1 | s) + 0x6D2B79F5 | 0) ^ s >>> 14) >>> 0 & 0xffffff;
// 동그라미 넓이의 비율 p만큼 차는 물 높이(0~1, 아래에서)
const level = p => { if (p <= 0) return 0; if (p >= 1) return 1; let a = 0, b = 1; for (let i = 0; i < 22; i++) { const h = (a + b) / 2, t = Math.acos(1 - 2 * h); (t - Math.sin(t) * Math.cos(t)) / Math.PI < p ? a = h : b = h; } return (a + b) / 2; };
const cutCR = (x1, y1, x2, y2, c) => { const dx = x2 - x1, dy = y2 - y1, t = Math.max(0, Math.min(1, ((c.x - x1) * dx + (c.y - y1) * dy) / (dx * dx + dy * dy || 1))); return Math.hypot(x1 + t * dx - c.x, y1 + t * dy - c.y); };
const segBox = (x1, y1, x2, y2, b) => { let t0 = 0, t1 = 1; const dx = x2 - x1, dy = y2 - y1; for (const [p, q] of [[-dx, x1 - b[0]], [dx, b[2] - x1], [-dy, y1 - b[1]], [dy, b[3] - y1]]) { if (!p) { if (q < 0) return 0; } else { const t = q / p; p < 0 ? t0 = Math.max(t0, t) : t1 = Math.min(t1, t); if (t0 > t1) return 0; } } return (t1 - t0) * Math.hypot(dx, dy); };
const cross = (a, b, c, d) => { const o = (p, q, r) => (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x); return o(a, b, c) * o(a, b, d) < 0 && o(c, d, a) * o(c, d, b) < 0; };
const memo = {};
// 노드 n = {r 반지름, w 이름 너비, h 이름 높이(동그라미 아래, 안에 있으면 0)}. 겹침, 선 교차, 선이 이름을 지나는 것에 벌점을 주고 담금질로 자리를 찾는다.
// init = 다른 크기에서 이미 잡은 자리(0~1). 주면 그 배치를 닮게 잡아, 탭을 옮겨도 도메인이 제자리에 있다.
function layout(N, E, W, H, init, tries = 6) {
  const P = 10; let best = null;
  const lim = n => { const x = Math.max(n.r, n.w / 2) + 3; return [x, W - x, n.r + 3 + (n.s < 0 ? n.h : 0), H - n.r - 3 - (n.s < 0 ? 0 : n.h)]; }, box = n => n.s < 0 ? [n.x - n.w / 2 - 3, n.y - n.r - n.h, n.x + n.w / 2 + 3, n.y - n.r] : [n.x - n.w / 2 - 3, n.y + n.r, n.x + n.w / 2 + 3, n.y + n.r + n.h];
  const pill = e => { const a = N[e.a], b = N[e.b], d = Math.hypot(b.x - a.x, b.y - a.y) || 1, t = (a.r + (d - a.r - b.r) / 2) / d; return {x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, r: 24}; };
  const nn = (a, b) => { let c = 0; const g = a.r + b.r + P * 1.6 - Math.hypot(a.x - b.x, a.y - b.y); if (g > 0) c += 60 + g * 8; for (const [p, q] of [[a, b], [b, a]]) if (p.h) { const u = box(p), dx = Math.max(u[0] - q.x, 0, q.x - u[2]), dy = Math.max(u[1] - q.y, 0, q.y - u[3]), k = q.r + P - Math.hypot(dx, dy); if (k > 0) c += 60 + k * 8; }
    if (a.h && b.h) { const u = box(a), v = box(b), w = Math.min(u[2], v[2]) - Math.max(u[0], v[0]) + 6, h = Math.min(u[3], v[3]) - Math.max(u[1], v[1]) + 6; if (w > 0 && h > 0) c += 60 + Math.min(w, h) * 8; } return c; };
  const en = (e, i) => { const a = N[e.a], b = N[e.b], n = N[i]; let c = 0; if (i !== e.a && i !== e.b) { const g = n.r + 12 - cutCR(a.x, a.y, b.x, b.y, n); if (g > 0) c += 40 + g * 4; } if (n.h) { const k = segBox(a.x, a.y, b.x, b.y, box(n)); if (k > 0) c += 30 + k * 2; }
    if (e.k) { const p = pill(e), g = n.r + p.r + 4 - Math.hypot(p.x - n.x, p.y - n.y); if (g > 0) c += 40 + g * 5; if (n.h) { const u = box(n), k = p.r + 4 - Math.hypot(Math.max(u[0] - p.x, 0, p.x - u[2]), Math.max(u[1] - p.y, 0, p.y - u[3])); if (k > 0) c += 40 + k * 5; } } return c; };
  const el = e => { const a = N[e.a], b = N[e.b], d = Math.hypot(a.x - b.x, a.y - b.y) - a.r - b.r, w = e.k ? 78 : 56; return Math.abs(d - w) * (d < w ? 1.6 : .28); };
  const ee = (e, f) => { let c = 0; if (e.a !== f.a && e.a !== f.b && e.b !== f.a && e.b !== f.b && cross(N[e.a], N[e.b], N[f.a], N[f.b])) c += 160; if (e.k && f.k) { const p = pill(e), q = pill(f), g = 56 - Math.hypot(p.x - q.x, p.y - q.y); if (g > 0) c += 40 + g * 4; } return c; };
  const mid = n => (Math.abs(n.x - W / 2) * H / W + Math.abs(n.y + (n.s < 0 ? -n.h : n.h) / 2 - H / 2)) * (.02 + n.r * .0009) + (n.s < 0 ? 4 : 0);
  const home = (n, i) => init ? Math.hypot(n.x - init[i][0] * W, n.y - init[i][1] * H) * .25 : 0;
  const at = i => { let c = mid(N[i]) + home(N[i], i); N.forEach((m, j) => { if (j !== i) c += nn(N[i], m); }); E.forEach((e, k) => { const mine = e.a === i || e.b === i; c += en(e, i); if (mine) { c += el(e); N.forEach((m, j) => { if (j !== i) c += en(e, j); }); E.forEach((f, q) => { if (q !== k) c += ee(e, f); }); } }); return c; };
  const all = () => { let c = 0; N.forEach((n, i) => { c += mid(n) + home(n, i); for (let j = i + 1; j < N.length; j++) c += nn(n, N[j]); }); E.forEach((e, k) => { c += el(e); N.forEach((m, j) => c += en(e, j)); for (let q = k + 1; q < E.length; q++) c += ee(e, E[q]); }); return c; };
  // 겹침이나 교차가 하나라도 남았나
  const hard = () => { let c = 0; N.forEach((n, i) => { for (let j = i + 1; j < N.length; j++) c += nn(n, N[j]); }); E.forEach((e, k) => { N.forEach((m, j) => c += en(e, j)); for (let q = k + 1; q < E.length; q++) c += ee(e, E[q]); }); return c; };
  for (let s = 0; s < tries; s++) { const R0 = rnd(77 + s * 131), R = () => R0() / 0x1000000; N.forEach((n, i) => { n.s = init && init[i][2] || 1; const l = lim(n); if (init && s < 3) { n.x = Math.max(l[0], Math.min(l[1], init[i][0] * W)); n.y = Math.max(l[2], Math.min(l[3], init[i][1] * H)); return; } n.x = l[0] + R() * (l[1] - l[0]); n.y = l[2] + R() * (l[3] - l[2]); });
    const M = 260 * N.length; for (let k = 0; k < M; k++) { const q = (1 - k / M) * (init && s < 3 ? .35 : 1), i = Math.floor(R() * N.length), n = N[i], ox = n.x, oy = n.y, os = n.s, c0 = at(i), z = 8 + q * q * Math.max(W, H) * .5; if (n.h && R() < .08) n.s = -n.s; const l = lim(n); if (R() < .06 * q) { n.x = l[0] + R() * (l[1] - l[0]); n.y = l[2] + R() * (l[3] - l[2]); } else { n.x += (R() - .5) * z; n.y += (R() - .5) * z; } n.x = Math.max(l[0], Math.min(l[1], n.x)); n.y = Math.max(l[2], Math.min(l[3], n.y)); const d = at(i) - c0; if (d > 0 && R() > Math.exp(-d / (.5 + 60 * q * q))) { n.x = ox; n.y = oy; n.s = os; } }
    const c = all(), h = hard(); if (!best || h < best.h || h === best.h && c < best.c) best = {c, h, p: N.map(n => [n.x, n.y, n.s])}; if (!best.h && tries < 9 && (s > 1 || init)) break; }
  return best;
}
// 물이 찬 동그라미. 앞 높이에서 새 높이로 천천히 바뀐다(pour).
const LV = {}; let uid = 0;
function pool(key, c, x, y, r, plain) {
  const id = "p" + uid++, n = c.n || 1, H = [c.sure / n, (c.sure + c.est) / n, (c.sure + c.est + c.add) / n].map(p => 2 * r * level(p)), old = LV[key] || [0, 0, 0]; LV[key] = H.map(h => h / r);
  const wave = `V${n1(y + r)}H${n1(x - r)}V${n1(y - r)}`, lay = (k, cls) => { const h = H[k]; if (h <= 0 && !old[k]) return ""; return `<g class="liq" style="transform:translateY(${n1(2 * r - old[k] * r)}px)" data-y="${n1(2 * r - h)}"><rect x="${n1(x - r)}" y="${n1(y - r)}" width="${n1(2 * r)}" height="${n1(2 * r + 4)}" class="${cls}"/></g>`; };
  if (!c.n) return `<circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r - 1)}" class="fc nil m"/>`;
  return `<clipPath id="${id}"><circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r - 1)}"/></clipPath><circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r - 1)}" class="fq"/><g clip-path="url(#${id})">${lay(2, "fh")}${c.est || old[1] ? lay(1, "fl") + lay(1, "fdot") : ""}${lay(0, "fl")}</g><circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(r - 1.25)}" class="no m ${plain ? "pk" : ""} ${c.f >= c.n ? "eu" : "em"}"/>`;
}
const pour = () => { const g = $$("#cmap .liq"); if (!g.length) return; g[0].getBoundingClientRect(); requestAnimationFrame(() => g.forEach(e => e.style.transform = `translateY(${e.dataset.y}px)`)); };
const DOTS = `<defs><pattern id="dots" width="11" height="11" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.7" class="fb"/><circle cx="8.5" cy="8.5" r="1.7" class="fb"/></pattern></defs>`;
// 관계 위의 작은 통: 두 도메인을 함께 쓰는 규칙 가운데 지키는 몫
const pillS = (D, L, x, y) => { const c = sum(D, L.l), w = 50, h = 28, id = "p" + uid++; return `<clipPath id="${id}"><rect x="${n1(x - w / 2)}" y="${n1(y - h / 2)}" width="${w}" height="${h}" rx="14"/></clipPath><rect x="${n1(x - w / 2)}" y="${n1(y - h / 2)}" width="${w}" height="${h}" rx="14" class="fq"/><g clip-path="url(#${id})"><rect x="${n1(x - w / 2)}" y="${n1(y - h / 2)}" width="${n1(w * c.f / c.n)}" height="${h}" class="fl"/></g><rect x="${n1(x - w / 2)}" y="${n1(y - h / 2)}" width="${w}" height="${h}" rx="14" class="no m pil ${c.f >= c.n ? "eu" : "em"}"/>${T(x, y + 5.5, `${c.f}/${c.n}`, "mid s15 b")}`; };
const areaBtn = (D, a, act, s) => { const c = sum(D, a.l); return `<g data-cm="${act}:${esc(a.n)}" tabindex="0" role="button" aria-label="${esc(a.ko)}, ${c.n ? `규칙 ${c.n}개 중 ${c.f}개를 지킴` : "찾은 규칙 없음"}">${s}</g>`; };

const Graph = {
  // 도메인 동그라미의 크기: 넓이가 규칙 수에 비례한다. 이름이 안에 못 들어가면 아래에 쓴다.
  nodes(D, W, H, mini, f = 1) {
    const tot = D.areas.reduce((s, a) => s + Math.max(a.l.length, 1.5), 0), k = f * Math.min(Math.sqrt(W * H * (mini ? .2 : W < 640 ? .24 : .29) / Math.PI / tot), (mini ? 62 : W < 640 ? 84 : 142) / Math.sqrt(Math.max(...D.areas.map(a => a.l.length)))), z = mini ? 15 : W < 640 ? 16 : 18;
    return D.areas.map(a => { const n = a.l.length, r = Math.max(mini ? 13 : 17, k * Math.sqrt(Math.max(n, .6))), nw = tw(a.ko, z), inn = r * 1.62 > nw && r > z * 2.1, big = Math.max(z, Math.min(z * 1.7, r * .36, r * 1.5 / tw(a.ko, 1))); return {a, r, inn, z: inn ? big : z, w: inn ? 0 : Math.max(nw, n ? 34 : 0) + 4, h: inn ? 0 : n ? z * 2.3 : z * 1.3}; });
  },
  picture(D, W, H, act, mini) {
    const {N, E} = this.solve(D, W, H, mini);
    const line = e => { const a = N[e.a], b = N[e.b], d = Math.hypot(b.x - a.x, b.y - a.y), ux = (b.x - a.x) / d, uy = (b.y - a.y) / d, x1 = a.x + ux * a.r, y1 = a.y + uy * a.r, x2 = b.x - ux * b.r, y2 = b.y - uy * b.r, hit = `<path d="M${n1(x1)},${n1(y1)}L${n1(x2)},${n1(y2)}" class="lhit"/>`; const s = `<path d="M${n1(x1)},${n1(y1)}L${n1(x2)},${n1(y2)}" class="rel m"/>`;
      return mini ? s : `<g data-cm="link:${e.l.i}" data-tip="${esc(e.l.ko)}" tabindex="0" role="button" aria-label="${esc(e.l.ko)}${e.k ? `, 함께 쓰는 규칙 ${e.l.l.length}개` : ""}">${hit}${s}${e.k ? pillS(D, e.l, (x1 + x2) / 2, (y1 + y2) / 2) : ""}</g>`; };
    return svg(W, H, DOTS + E.map(line).join("") + N.map((n, i) => { const c = sum(D, n.a.l), y = n.inn ? n.y : n.s < 0 ? n.y - n.r - (c.n ? n.z * 1.4 : n.z * .38) : n.y + n.r + n.z * 1.05, lab = n.inn ? T(n.x, y - n.z * .12, n.a.ko, "mid b", `style="font-size:${n1(n.z)}px"`) + T(n.x, y + n.z * 1.0, `${c.f}/${c.n}`, "mid", `style="font-size:${n1(Math.max(15, n.z * .84))}px"`) : T(n.x, y, n.a.ko, "mid b", `style="font-size:${n.z}px"`) + (c.n ? T(n.x, y + n.z * 1.08, `${c.f}/${c.n}`, "mid", `style="font-size:${Math.max(15, n.z * .88)}px"`) : "");
      return areaBtn(D, n.a, act, `<circle cx="${n1(n.x)}" cy="${n1(n.y)}" r="${n1(n.r + 3)}" class="hit"/>${pool(`${D.key}.${n.a.n}`, c, n.x, n.y, n.r, n.a.p)}${lab}`); }).join(""), `${D.title} 도메인 그래프`, "graph");
  },
  // 겹치거나 선이 엉키면 동그라미를 조금씩 줄여 가며 다시 잡는다
  solve(D, W, H, mini) {
    const key = [D.key, W, H, !!mini].join(); if (memo[key]) return memo[key];
    const ix = Object.fromEntries(D.areas.map((a, i) => [a.n, i])), E = D.links.map(l => ({a: ix[l.a], b: ix[l.b], k: l.l.length && !mini ? 1 : 0, l})); let best = null;
    const init = D.pos[mini ? "m" : W >= 640 ? "w" : "n"]; // 미리 잡아 둔 자리: 넓은 화면, 휴대폰, 직접 채우기 옆 그림
    for (const f of [1, .93, .86, .79, .72, .65, .58]) { const N = this.nodes(D, W, H, mini, f), P = layout(N.map(n => ({r: n.r, w: n.w, h: n.h})), E, W, H, init, 2); if (!best || P.h < best.P.h) best = {N, P}; if (!P.h) break; }
    best.N.forEach((n, i) => { n.x = best.P.p[i][0]; n.y = best.P.p[i][1]; n.s = best.P.p[i][2]; }); return memo[key] = {N: best.N, E};
  },
  size(D, W, mini) { const n = D.areas.length; return mini ? (n > 10 ? 420 : 340) : W < 640 ? Math.max(500, 280 + n * 34) : W < 960 ? 640 : 620; },
  key(D) { const c = (cls, more = "") => `<svg width="24" height="24" aria-hidden="true"><circle cx="12" cy="12" r="10.5" class="${cls}"/>${more}</svg>`, id = "k" + uid++;
    return `<p class="ckey"><span><svg width="24" height="24" aria-hidden="true">${DOTS.replace("dots", id)}<clipPath id="${id}c"><circle cx="12" cy="12" r="10.5"/></clipPath><circle cx="12" cy="12" r="10.5" class="fq"/><rect x="0" y="12" width="24" height="12" class="fl" clip-path="url(#${id}c)"/><circle cx="12" cy="12" r="10.5" class="no em"/></svg>파란 만큼 테스트가 지킴</span>${D.rules.some(r => r.g === "f" && r.st) ? `<span><svg width="24" height="24" aria-hidden="true">${DOTS.replace("dots", id + "d")}<circle cx="12" cy="12" r="11" class="fl"/><circle cx="12" cy="12" r="11" style="fill:url(#${id}d)"/></svg>점무늬는 추정</span>` : ""}${D.areas.some(a => !a.l.length) ? `<span>${c("fc nil")}찾은 규칙 없음</span>` : ""}${D.areas.some(a => a.p) ? `<span>${c("fq em pk")}이어진 도메인이 없는 코드</span>` : ""}${D.links.some(l => l.l.length) ? `<span><svg width="34" height="24" aria-hidden="true"><rect x="1.5" y="3" width="31" height="18" rx="9" class="fq em"/></svg>두 도메인에 걸친 규칙</span>` : ""}</p>`; }
};

const Detail = {
  // 도메인에 매달린 값과 API. 규칙은 한 번만 나온다: 보는 값이 있으면 그 값에, 없으면 API에 매단다.
  sats(D, an, quiet) {
    const a = D.areas.find(x => x.n === an), M = new Map(), put = (k, o, r) => { if (!M.has(k)) M.set(k, {...o, l: [], all: []}); M.get(k).l.push(r); };
    const code = (e) => D.esrc[e] ? ext(url(D, ...D.esrc[e]), `<code>${esc(e)}</code>`) : `<code>${esc(e)}</code>`, fl = k => { const f = a.fields.find(x => x[0] === k); return f ? `<p>${ext(url(D, f[1], f[2]), `${esc(base(f[1]))} ${f[2]}번째 줄`)}</p>` : ""; };
    a.l.forEach(r => { if (r.keys.length && !a.p) put("v" + r.keys[0], {kind: "v", t: fko(r.keys[0]), src: fl(r.keys[0]), k: r.keys[0]}, r); else { const k = "e" + r.e.join(); put(k, {kind: "e", t: !r.e.length ? "이어진 API를 못 찾음" : r.e.length > 1 ? `API ${r.e.length}개에 함께 걸림` : D.eps[r.e[0]], es: r.e, src: r.e.length ? `<p>${r.e.map(i => code(D.eps[i])).join("<br>")}</p>` : ""}, r); } });
    // 다른 값도 함께 보는 규칙이 처음 나오지 않은 값도 자리를 갖는다
    if (!a.p) a.l.forEach(r => r.keys.slice(1).forEach(k => { if (!M.has("v" + k)) M.set("v" + k, {kind: "v", t: fko(k), src: fl(k), k, l: []}); }));
    const o = [...M.values()]; o.forEach(s => { s.touch = s.kind === "v" ? a.l.filter(r => r.keys.includes(s.k)) : a.l.filter(r => r.e.some(e => s.es.includes(e))); if (!s.l.length) s.only = true; });
    if (quiet) { a.fields.forEach(f => { if (!M.has("v" + f[0])) o.push({kind: "v", t: fko(f[0]), l: []}); }); a.quiet.forEach(e => o.push({kind: "e", t: e, l: []})); o.forEach(s => { if (s.only) s.l = s.touch; }); }
    return o.sort((x, y) => (x.kind > y.kind) - (x.kind < y.kind) || y.l.length - x.l.length);
  },
  draw(D, W) {
    const a = D.areas.find(x => x.n === cur.area), c = sum(D, a.l), sat = this.sats(D, a.n), src = a.src ? ext(url(D, ...a.src), `${esc(a.n)}.java`) : a.p && D.repo ? esc(a.n) + " 패키지" : "", used = new Set(a.l.flatMap(r => r.keys)), qf = a.fields.filter(f => !used.has(f[0]));
    const near = D.links.filter(l => l.a === a.n || l.b === a.n).map(l => ({l, a: D.areas.find(x => x.n === (l.a === a.n ? l.b : l.a))}));
    return `<p class="cback"><a class="btn" href="${addr(last)}">‹ ${NAME[last]}</a>${src ? `<span class="mut">${src}</span>` : ""}</p><h2>${c.n ? c.f ? `${esc(a.ko)} 규칙 ${N(c.n, `${a.ko} 규칙`, a.l)}개 중 ${N(c.f, `${a.ko}에서 지키는 규칙`, a.l.filter(r => ok(D, r)))}개를 지켜요` : `${esc(a.ko)} 규칙 ${N(c.n, `${a.ko} 규칙`, a.l)}개가 모두 비었어요` : `${esc(a.ko)}에서 찾은 규칙이 없어요`}</h2>${added(D)}${c.n ? `<p class="ckey">${KEYDOT(D)}</p>` : ""}<div class="cstage">${W < 860 ? this.tree(D, a, c, sat, near, W) : this.star(D, a, c, sat, near, W)}</div>
${c.n > c.f - c.add ? `<p style="margin-top:18px"><button class="btn" data-cm="tofill:${esc(a.n)}">${esc(a.ko)} 직접 채우기 ›</button></p>` : ""}
${qf.length || a.quiet.length ? `<p class="mut cquiet">${qf.length ? `규칙이 없는 값: ${qf.map(f => ext(url(D, f[1], f[2]), esc(fko(f[0])))).join(", ")}<br>` : ""}${a.quiet.length ? `규칙이 없는 API: ${a.quiet.map(e => ext(url(D, ...D.esrc[e]), `<code>${esc(e)}</code>`)).join(", ")}` : ""}</p>` : ""}
${c.n ? `<details class="cdef"><summary>규칙 이름으로 보기</summary>${rows(D, bad1st(a.l))}</details>` : ""}`;
  },
  hot(s, i) { const q = cur.sel; return !q ? "" : q.r ? (s.kind === "v" ? q.r.keys.includes(s.k) : s.es.some(e => q.r.e.includes(e))) || s.l.includes(q.r) ? "hot" : "dim" : q.s === i ? "hot" : "dim"; },
  bead(D, r, x, y, R) { const q = cur.sel, on = q?.r === r; return `<g data-r="${r.i}" tabindex="0" role="button" aria-label="${esc(say(D, r))}" class="fade ${q?.r && !on ? "dim" : ""}"><circle cx="${n1(x)}" cy="${n1(y)}" r="${R + 3}" class="hit"/>${on ? `<circle cx="${n1(x)}" cy="${n1(y)}" r="${R + 4}" class="no ring"/>` : ""}${face(r.g, r.st, x, y, R, D.add.has(r.i))}</g>`; },
  neighbor(D, q, x, y, r, side) { const c = sum(D, q.a.l); return areaBtn(D, q.a, "dom", `<circle cx="${n1(x)}" cy="${n1(y)}" r="${r + 3}" class="hit"/>${pool(`${D.key}.${q.a.n}.n`, c, x, y, r, q.a.p)}${side ? T(x + r + 9, y + 6, q.a.ko, "b") : T(x, y + (side === 0 ? -r - 9 : r + 20), q.a.ko, "mid b")}`); },
  // 넓은 화면: 가운데 도메인, 왼쪽 API, 오른쪽 값, 위아래 이웃 도메인
  star(D, a, c, sat, near, W) {
    const L = sat.map((s, i) => ({s, i})), E0 = L.filter(o => o.s.kind === "e"), V0 = L.filter(o => o.s.kind === "v"), one = !E0.length ? V0 : !V0.length ? E0 : null, half = one && one.length > 5, A = half ? one.filter((o, i) => i % 2 === 0) : E0, V = half ? one.filter((o, i) => i % 2) : V0, gap = near.length > 2 ? 116 : 84, R = 12, st = 2 * R + 6, up = near.slice(0, 3), dn = near.slice(3), r0 = Math.max(46, Math.min(104, 24 * Math.sqrt(Math.max(c.n, 1)))), rh = 50, mid = Math.max(A.length, V.length) * rh, H = Math.max(mid + 30, 2 * r0 + (up.length ? 150 : 40) + (dn.length ? 150 : 40), 320), bw = P => Math.max(1, ...P.map(o => o.s.l.length)) * st + 10, need = P => P.length ? r0 + gap + bw(P) + 22 + Math.min(300, Math.max(...P.map(o => tw(o.s.t)))) + 6 : r0 + 160, nl = need(A), nr = need(V), cx = Math.max(nl, Math.min(W - nr, W / 2 + (nl - nr) / 2)), cy = H / 2 + ((up.length ? 55 : 0) - (dn.length ? 55 : 0));
    const col = (P, d) => { if (!P.length) return ""; const lx = cx + d * (r0 + gap + bw(P)), room = d < 0 ? lx - 22 : W - lx - 22, g = Math.min(rh + 14, (H - 30) / P.length), y0 = H / 2 - g * (P.length - 1) / 2;
      return P.map((o, j) => { const y = y0 + j * g, bx = lx - d * bw(P), an = Math.atan2((y - cy) * .72, d * (r0 + 60)), sx = cx + Math.cos(an) * r0, sy = cy + Math.sin(an) * r0, hot = this.hot(o.s, o.i), ls = wrap(o.s.t, room, 16), tx = lx + d * 16;
        return `<g class="fade ${hot}"><path d="M${n1(sx)},${n1(sy)}C${n1(sx + d * 46)},${n1(sy + (y - sy) * .35)} ${n1(bx - d * 34)},${n1(y)} ${n1(bx)},${n1(y)}H${n1(lx)}" class="spoke ${o.s.only ? "only" : ""}"/><g data-cm="sat:${o.i}" tabindex="0" role="button" aria-label="${esc(o.s.t)}, 규칙 ${o.s.touch.length}개"><rect x="${n1(d < 0 ? 0 : lx - 9)}" y="${n1(y - g / 2 + 2)}" width="${n1(d < 0 ? lx + 9 : W - lx + 9)}" height="${n1(g - 4)}" class="hit"/>${o.s.kind === "e" ? `<rect x="${n1(lx - 6)}" y="${n1(y - 6)}" width="12" height="12" rx="2" class="knob m"/>` : `<circle cx="${n1(lx)}" cy="${n1(y)}" r="6.5" class="knob m"/>`}${ls.map((q, k) => T(tx, y + 5.5 + (k - (ls.length - 1) / 2) * 20, q, (d < 0 ? "end " : "") + (o.s.only ? "t2 lab" : "lab"))).join("")}</g></g>${good1st(o.s.l).map((r, k) => this.bead(D, r, bx + d * (R + 4 + k * st), y, R)).join("")}`; }).join(""); };
    const nb = (P, top) => P.map((q, j) => { const x = cx + (j - (P.length - 1) / 2) * 112, r = 30, y = top ? 62 : H - 62, d = Math.hypot(x - cx, y - cy), x1 = cx + (x - cx) * r0 / d, y1 = cy + (y - cy) * r0 / d, x2 = x - (x - cx) * r / d, y2 = y - (y - cy) * r / d; return `<g data-cm="link:${q.l.i}" data-tip="${esc(q.l.ko)}" tabindex="0" role="button" aria-label="${esc(q.l.ko)}"><path d="M${n1(x1)},${n1(y1)}L${n1(x2)},${n1(y2)}" class="lhit"/><path d="M${n1(x1)},${n1(y1)}L${n1(x2)},${n1(y2)}" class="rel m"/></g>${this.neighbor(D, q, x, y, r, top ? 0 : null)}`; }).join("");
    const z = Math.min(28, Math.max(17, r0 * 1.45 / tw(a.ko, 1)));
    return svg(W, H, DOTS + col(A, -1) + col(V, 1) + nb(up, true) + nb(dn, false) + `<g>${pool(`${D.key}.${a.n}`, c, cx, cy, r0, a.p)}${T(cx, cy - 2, a.ko, "mid b", `style="font-size:${n1(z)}px"`)}${c.n ? T(cx, cy + z, `${c.f}/${c.n}`, "mid", `style="font-size:${n1(z * .85)}px"`) : ""}</g>`, `${a.ko} 그래프`);
  },
  // 좁은 화면: 위에 도메인과 이웃, 아래로 뻗은 가지
  tree(D, a, c, sat, near, W) {
    const r0 = Math.max(40, Math.min(64, 15 * Math.sqrt(Math.max(c.n, 1)))), R = 11, st = 2 * R + 5, cx = r0 + 4, cy = Math.max(r0 + 4, near.length * 25 + 4), z = Math.min(22, Math.max(15, r0 * 1.45 / tw(a.ko, 1))); let y = cy + Math.max(r0, near.length * 25) + 22, s = "", rail = 0; const tx = 40;
    ["v", "e"].forEach(k => { const P = sat.map((x, i) => ({s: x, i})).filter(o => o.s.kind === k); if (!P.length) return; s += T(tx, y + 14, k === "v" ? "값" : "API", "t2 s15"); y += 28;
      P.forEach(o => { const m = o.s.l.length, per = Math.max(1, Math.floor((W - tx - 4) / st)), bw = m * st, side = bw < W * .42, lw = W - tx - 4 - (side ? bw + 10 : 0), ls = wrap(o.s.t, lw, 16), h1 = ls.length * 21, y0 = y + 12, h = side ? Math.max(h1, 28) : h1 + 6 + Math.ceil(m / per) * st, hot = this.hot(o.s, o.i); rail = y0 + 8;
        s += `<g class="fade ${hot}"><path d="M14,${n1(y0 - 6)}Q14,${n1(y0 + 8)} 28,${n1(y0 + 8)}" class="spoke"/><g data-cm="sat:${o.i}" tabindex="0" role="button" aria-label="${esc(o.s.t)}, 규칙 ${o.s.touch.length}개"><rect x="20" y="${n1(y - 2)}" width="${n1(lw + 20)}" height="${n1(Math.max(h1 + 20, 44))}" class="hit"/>${o.s.kind === "e" ? `<rect x="23" y="${n1(y0 + 2)}" width="12" height="12" rx="2" class="knob m"/>` : `<circle cx="29" cy="${n1(y0 + 8)}" r="6.5" class="knob m"/>`}${ls.map((q, j) => T(tx + 2, y0 + 13.5 + j * 21, q, o.s.only ? "t2 lab" : "lab")).join("")}</g></g>` + good1st(o.s.l).map((r, j) => side ? this.bead(D, r, W - 4 - R - (m - 1 - j) * st, y0 + 8, R) : this.bead(D, r, tx + 2 + R + (j % per) * st, y0 + h1 + 6 + R + Math.floor(j / per) * st, R)).join(""); y += Math.max(h + 18, 44); }); y += 10; });
    const nb = near.map((q, j) => { const x = r0 * 2 + 62, ny = cy + (j - (near.length - 1) / 2) * 50, d = Math.hypot(x - cx, ny - cy); return `<g data-cm="link:${q.l.i}" tabindex="0" role="button" aria-label="${esc(q.l.ko)}"><path d="M${n1(cx + (x - cx) * r0 / d)},${n1(cy + (ny - cy) * r0 / d)}L${n1(x - 18)},${n1(ny)}" class="lhit"/><path d="M${n1(cx + (x - cx) * r0 / d)},${n1(cy + (ny - cy) * r0 / d)}L${n1(x - 18)},${n1(ny)}" class="rel m"/></g>${this.neighbor(D, q, x, ny, 18, 1)}`; }).join("");
    return svg(W, y + 6, DOTS + (rail ? `<path d="M14,${n1(cy + r0 * .55)}V${n1(rail - 14)}" class="spoke"/>` : "") + s + nb + `<g>${pool(`${D.key}.${a.n}`, c, cx, cy, r0, a.p)}${T(cx, cy - 1, a.ko, "mid b", `style="font-size:${n1(z)}px"`)}${c.n ? T(cx, cy + z, `${c.f}/${c.n}`, "mid", `style="font-size:${n1(Math.max(15, z * .88))}px"`) : ""}</g>`, `${a.ko} 그래프`);
  }
};
const area = (D, n) => D.areas.find(a => a.n === n);
const linksOf = (D, n) => D.links.filter(l => l.a === n || l.b === n), other = (l, n) => l.a === n ? l.b : l.a;
const near = (D, n) => linksOf(D, n).map(l => other(l, n));
// 이 도메인을 건드리는 규칙: 자기 규칙과, 이 도메인을 함께 쓰는 다른 도메인의 규칙
const touch = (D, n) => D.rules.filter(r => r.a === n || r.u.includes(n));
const left = (D, l) => { const c = sum(D, l); return c.n - c.f; };
// 통: 확인된 몫, 추정(점무늬), 더해 본 몫, 빈 몫. 세로 통은 아래부터 찬다
const gauge = (x, y, w, h, c, rx = 6, up) => { const id = "g" + uid++, L = up ? h : w, a = L * c.sure / (c.n || 1), b = L * c.est / (c.n || 1), d = L * c.add / (c.n || 1), R = (from, len, k) => len > 0 ? up ? `<rect x="${n1(x)}" y="${n1(y + h - from - len)}" width="${n1(w)}" height="${n1(len)}" class="${k}"/>` : `<rect x="${n1(x + from)}" y="${n1(y)}" width="${n1(len)}" height="${n1(h)}" class="${k}"/>` : "", B = k => `<rect x="${n1(x + 1)}" y="${n1(y + 1)}" width="${n1(Math.max(0, w - 2))}" height="${n1(Math.max(0, h - 2))}" rx="${rx}" class="${k}"/>`;
  return c.n ? `<clipPath id="${id}">${B("")}</clipPath>${B("fq")}<g clip-path="url(#${id})">${R(0, a, "fl")}${R(a, b, "fl")}${R(a, b, "fdot")}${R(a + b, d, "fh")}</g>${B(`no pil m ${c.f >= c.n ? "eu" : "em"}`)}` : B("fc nil m"); };
const frac = c => c.n ? `${c.f}/${c.n}` : "";
const tapA = (D, a, s, tip) => areaBtn(D, a, "dom", s);
const tapL = (D, l, s) => `<g data-cm="link:${l.i}" data-tip="${esc(l.ko)}" tabindex="0" role="button" aria-label="${esc(l.ko)}${l.l.length ? `, 함께 쓰는 규칙 ${l.l.length}개` : ""}">${s}</g>`;
const box = (x, y, w, h, c = "hit", rx = 0) => `<rect x="${n1(x)}" y="${n1(y)}" width="${n1(Math.max(0, w))}" height="${n1(Math.max(0, h))}" rx="${rx}" class="${c}"/>`;
const PZ = (z, more = "") => `style="font-size:${n1(z)}px;${more}"`;
// 세로 글자: 한 글자씩 아래로
const VT = (x, y, s, z, c = "") => [...s.replace(/ /g, "")].map((q, i) => T(x, y + i * z * 1.12, q, "mid " + c, PZ(z))).join("");
const GKEY = (D, more = "") => { const id = "k" + uid++, b = (k, x = "") => `<svg width="30" height="20" aria-hidden="true"><rect x="1" y="2" width="28" height="16" rx="5" class="${k}"/>${x}</svg>`;
  return `<p class="ckey"><span>${b("fl eu pil")}테스트가 지킴</span><span>${b("fq em pil")}아직 못 지킴</span>${D.rules.some(r => r.g === "f" && r.st) ? `<span><svg width="30" height="20" aria-hidden="true">${DOTS.replace("dots", id)}<rect x="1" y="2" width="28" height="16" rx="5" class="fl"/><rect x="1" y="2" width="28" height="16" rx="5" style="fill:url(#${id})"/></svg>점무늬는 추정</span>` : ""}${D.add.size ? `<span>${b("fh eu pil")}더해 봄</span>` : ""}${more}</p>`; };
// 다른 동그라미나 이름을 지나면 가장 작게 휘어 비켜 간다
const bendy = (x1, y1, a, x2, y2, b, obs) => { const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, L = Math.hypot(x2 - x1, y2 - y1) || 1, nx = -(y2 - y1) / L, ny = (x2 - x1) / L; let best = null;
  for (let k = 0; k <= 30; k++) { const o = (k % 2 ? 1 : -1) * Math.ceil(k / 2) * 14, qx = mx + nx * o, qy = my + ny * o, at = t => [(1 - t) ** 2 * x1 + 2 * t * (1 - t) * qx + t * t * x2, (1 - t) ** 2 * y1 + 2 * t * (1 - t) * qy + t * t * y2]; let hit = 0; for (let t = .04; t < .97; t += .04) { const [x, y] = at(t); obs.forEach(c => { if (Math.hypot(x - c.x, y - c.y) < c.r || c.h && Math.abs(x - c.x) < c.w && y > c.y0 && y < c.y0 + c.h) hit++; }); } if (!best || hit < best.hit) best = {hit, qx, qy, o}; if (!hit) break; }
  const {qx, qy} = best, ua = Math.hypot(qx - x1, qy - y1) || 1, ub = Math.hypot(qx - x2, qy - y2) || 1; return `M${n1(x1 + (qx - x1) / ua * a)},${n1(y1 + (qy - y1) / ua * a)}Q${n1(qx)},${n1(qy)} ${n1(x2 + (qx - x2) / ub * b)},${n1(y2 + (qy - y2) / ub * b)}`; };
const fitz = (s, r) => Math.max(15, Math.min(26, r * .42, r * 1.6 / tw(s, 1)));

/* ---------- 화면 셋 ---------- */
const V = {};
V.graph = {ask: "동그라미가 도메인이고, 규칙이 많을수록 커요. 누르면 그 도메인의 값과 API가 열려요.",
  head(D) { const c = sum(D, D.rules); return c.f ? `업무 규칙 ${N(c.n, "업무 규칙 전체", D.rules)}개 중 ${N(c.f, "테스트가 지키는 규칙", D.rules.filter(r => ok(D, r)))}개를 테스트가 지켜요` : `업무 규칙 ${N(c.n, "업무 규칙 전체", D.rules)}개를 지키는 테스트가 없어요`; },
  pic: (D, W) => Graph.picture(D, W, Graph.size(D, W), "dom"), key: D => Graph.key(D)};
// 고른 도메인을 가운데 두고, 관계를 따라 번지는 물결
V.ripple = {ask: "가운데 도메인을 고치면 이어진 도메인으로 번져요. 동그라미를 누르면 가운데가 바뀌어요.", weak: "두 도메인을 함께 쓴다고 도구가 적은 규칙만 세요. 데이터베이스나 다른 서비스를 거친 영향은 들어 있지 않아요.", c: {},
  pickc(D) { return this.c[D.key] ??= [...D.areas].sort((a, b) => (near(D, b.n).length > 0) - (near(D, a.n).length > 0) || left(D, touch(D, b.n)) - left(D, touch(D, a.n)) || near(D, b.n).length - near(D, a.n).length)[0].n; },
  head(D) { const n = this.pickc(D), t = touch(D, n), k = area(D, n).ko; const no = t.filter(r => !ok(D, r)); return t.length ? `${josa(esc(k), "을", "를")} 고치면 규칙 ${N(t.length, `${josa(k, "을", "를")} 고치면 흔들리는 규칙`, t)}개가 흔들려요. ${no.length === t.length ? "모두 아직 못 지켜요" : no.length ? `${N(no.length, "흔들리는데 아직 못 지키는 규칙", no)}개는 아직 못 지켜요` : "모두 테스트가 지켜요"}` : `${josa(esc(k), "은", "는")} 고쳐도 흔들리는 규칙이 없어요`; },
  pic(D, W, S) {
    const n0 = this.pickc(D), dist = {[n0]: 0}, par = {}, q = [n0]; while (q.length) { const n = q.shift(); near(D, n).forEach(m => { if (dist[m] == null) { dist[m] = dist[n] + 1; par[m] = n; q.push(m); } }); }
    const key = `rip${D.key}${W}${n0}`, gw = S ? W : Math.min(W * .62, 700), cx = gw / 2, R1 = D.areas.filter(a => dist[a.n] === 1), R2 = D.areas.filter(a => dist[a.n] === 2), R3 = D.areas.filter(a => dist[a.n] > 2), far = D.areas.filter(a => dist[a.n] == null), nr = R3.length ? 3 : R2.length ? 2 : 1, tall = S && nr > 1 ? 1.25 : 1, r0 = S ? 46 : 58, rr = S ? 21 : 27;
    const rx = k => [0, ...(nr === 1 ? [gw * (S ? .34 : .3)] : nr === 2 ? [gw * (S ? .27 : .24), gw * (S ? .41 : .42)] : [gw * (S ? .25 : .2), gw * (S ? .36 : .33), gw * (S ? .42 : .45)])][k], ry = k => S ? [0, ...(nr === 1 ? [128] : nr === 2 ? [122, 232] : [120, 215, 310])][k] : [0, ...(nr === 1 ? [170] : nr === 2 ? [142, 262] : [130, 225, 320])][k], cy = ry(nr) + rr + 26, H = cy * 2 + 22;
    const pos = memo[key] ??= (() => { const L = [R1, R2, R3], lab = a => ({w: Math.max(tw(a.ko), 36) + 6, h: 40}), P = {[n0]: [cx, cy, r0]}; let best = null; const RN = rnd(5), rr0 = () => RN() / 0x1000000;
      const pt = (k, t) => [cx + Math.cos(t) * rx(k), cy + Math.sin(t) * ry(k)], N = L.flatMap((l, k) => l.map(a => ({a, k: k + 1}))), cost = A => { const Q = N.map((n, i) => { const [x, y] = pt(n.k, A[i]), b = lab(n.a); return {x, y, n, b: [Math.min(x - rr, x - b.w / 2), y - rr, Math.max(x + rr, x + b.w / 2), y + rr + b.h]}; }), C = [cx - r0 - 4, cy - r0 - 4, cx + r0 + 4, cy + r0 + 4]; let c = 0; const ov = (a, b) => { const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]) + 6, h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]) + 4; return w > 0 && h > 0 ? 100 + w * h * .2 : 0; }; Q.forEach((p, i) => { c += ov(p.b, C); if (p.b[0] < 0) c += 100 - p.b[0] * 9; if (p.b[2] > gw) c += 100 + (p.b[2] - gw) * 9; for (let j = i + 1; j < Q.length; j++) { c += ov(p.b, Q[j].b); if (Q[j].n.k === p.n.k) c += 90 * gw / (30 + Math.hypot(p.x - Q[j].x, p.y - Q[j].y)); } });
          const xy = m => m === n0 ? [cx, cy] : (z => [z.x, z.y])(Q.find(z => z.n.a.n === m)); D.links.forEach(l => { if (dist[l.a] == null || dist[l.b] == null) return; const a = xy(l.a), b = xy(l.b); c += Math.hypot(a[0] - b[0], a[1] - b[1]) * .12; if (l.a !== n0 && l.b !== n0) { const d = cutCR(...a, ...b, {x: cx, y: cy}); if (d < r0 + 14) c += 260 + (r0 + 14 - d) * 6; } Q.forEach(p => { if (p.n.a.n === l.a || p.n.a.n === l.b) { const lb = [p.x - lab(p.n.a).w / 2, p.y + rr + 3, p.x + lab(p.n.a).w / 2, p.y + rr + 40]; if (segBox(...a, ...b, lb) > 0) c += 45; } else if (segBox(...a, ...b, p.b) > 0) c += 60; }); }); return c; };
      for (let s = 0; s < 10; s++) { let A = N.map((n, i) => { const l = L[n.k - 1]; return -Math.PI / 2 + (l.indexOf(n.a) + .5 * (n.k - 1)) * 2 * Math.PI / l.length + rr0() * 1.2; }), c = cost(A); for (let k = 0; k < 420 && N.length; k++) { const i = Math.floor(rr0() * N.length), o = A[i], t = 1 - k / 420; A[i] += (rr0() - .5) * (6 * t * t + .15); const d = cost(A); if (d > c && rr0() > Math.exp((c - d) / (1 + 30 * t))) A[i] = o; else c = d; } if (!best || c < best.c) best = {c, A: [...A]}; }
      N.forEach((n, i) => P[n.a.n] = [...pt(n.k, best.A[i]), rr]); return P; })();
    let s = ""; for (let k = nr; k > 0; k--) s += `<ellipse cx="${n1(cx)}" cy="${n1(cy)}" rx="${n1(rx(k))}" ry="${n1(ry(k))}" class="wave w${k}"/>`;
    D.links.forEach(l => { if (!pos[l.a] || !pos[l.b]) return; const [x1, y1, a] = pos[l.a], [x2, y2, b] = pos[l.b], pth = bendy(x1, y1, a, x2, y2, b, Object.entries(pos).map(([n, [x, y, r]]) => ({x, y, r: n === l.a || n === l.b ? 0 : r + 9, y0: y + r + 3, h: n === n0 ? 0 : 20, w: tw(area(D, n).ko) / 2 + 4}))); s += tapL(D, l, `<path d="${pth}" class="lhit"/><path d="${pth}" class="rel m ${l.a === n0 || l.b === n0 ? "hotl" : ""}"/>`); });
    Object.entries(pos).forEach(([n, [x, y, r]]) => { const a = area(D, n), mine = n === n0, l = mine ? a.l : a.l.filter(q => q.u.includes(n0)), c = sum(D, l), nm = mine ? fitz(a.ko, r) : 16; s += (mine ? areaBtn(D, a, "dom", box(x - r, y - r, 2 * r, 2 * r) + pool(`${D.key}.${n}.r`, c, x, y, r, a.p) + T(x, y - 1, a.ko, "mid b", PZ(nm)) + T(x, y + nm + 1, frac(c) || "규칙 없음", "mid", PZ(Math.max(15, nm * .85)))) : areaBtn(D, a, "rip", box(x - r, y - r, 2 * r, 2 * r + 40) + (c.n ? pool(`${D.key}.${n}.r`, c, x, y, r, a.p) + T(x, y + 5.5, frac(c), "mid b s15") : `<circle cx="${n1(x)}" cy="${n1(y)}" r="${r - 1}" class="fc nil m"/>`) + T(x, y + r + 18, a.ko, "mid b"))); });
    // 순위: 고쳤을 때 테스트 없이 흔들리는 규칙이 많은 순서
    const rank = [...D.areas].filter(a => touch(D, a.n).length).sort((a, b) => left(D, touch(D, b.n)) - left(D, touch(D, a.n))), mx = Math.max(...rank.map(a => touch(D, a.n).length)), x0 = S ? 0 : gw + 40, w = W - x0, nm = Math.min(w * .4, Math.max(...rank.map(a => tw(a.ko))) + 12), rh = 44; let y = S ? H + 30 : 20;
    s += T(x0, y, "고치면 흔들리는 규칙", "b", PZ(18)); y += 16; rank.forEach(a => { const c = sum(D, touch(D, a.n)), ls = wrap(a.ko, nm - 8, 16), bw = Math.max(10, (w - nm - 52) * c.n / mx); s += areaBtn(D, a, "rip", box(x0, y, w, rh) + (a.n === n0 ? box(x0, y + 2, w, rh - 4, "fc", 10) : "") + ls.map((q, j) => T(x0 + 6, y + rh / 2 + 5.5 + (j - (ls.length - 1) / 2) * 18, q, a.n === n0 ? "b" : "")).join("") + gauge(x0 + nm, y + 10, bw, rh - 20, c, Math.min(6, bw / 3)) + T(x0 + nm + bw + 6, y + rh / 2 + 5.5, frac(c), "s15")); y += rh; });
    if (far.length && nr) { const t = `관계가 없어 번지지 않는 곳: ${far.map(a => a.ko).join(", ")}`, ls = wrap(t, S ? W : gw, 15), yy = S ? y + 26 : H + 10; s += ls.map((q, j) => T(0, yy + j * 21, q, "t2 s15")).join(""); y = Math.max(y, yy + ls.length * 21); }
    return svg(W, Math.max(y + 6, S ? 0 : H + 34), DOTS + s, `${D.title} 파급 물결`);
  },
  key: D => GKEY(D)};
// 가로 = 이어진 도메인 수, 세로 = 아직 못 지키는 규칙 수
V.rank = {ask: "위로 갈수록 많이 비었고, 오른쪽으로 갈수록 많이 이어져 있어요.", weak: "세로 자리는 순서에 맞추되 겹치지 않게 조금 벌렸어요. 업무의 중요도나 매출은 들어 있지 않아요.",
  head(D) { const L = [...D.areas].sort((a, b) => left(D, b.l) - left(D, a.l)), a = L[0], b = [...D.areas].filter(x => left(D, x.l)).sort((x, y) => near(D, y.n).length - near(D, x.n).length || left(D, y.l) - left(D, x.l))[0]; return !left(D, a.l) ? "빈 도메인이 없어요" : !b || a === b ? `${josa(a.ko, "이", "가")} 가장 많이 비었고 가장 많이 이어져 있어요` : `가장 빈 곳은 ${a.ko}, 가장 많이 이어진 곳은 ${josa(b.ko, "이에요", "예요")}`; },
  pic(D, W, S) {
    const bend = (p, q, r, P) => Object.entries(P).some(([n, [x, y]]) => !(x === p[0] && y === p[1]) && !(x === q[0] && y === q[1]) && cutCR(p[0], p[1], q[0], q[1], {x, y}) < r + 5);
    const cn = [...new Set(D.areas.map(a => near(D, a.n).length))].sort((a, b) => a - b), r = S ? 21 : 27, lg = S ? 0 : 30, cw = (W - lg) / cn.length, mx = Math.max(1, ...D.areas.map(a => left(D, a.l))), lines = a => wrap(a.ko, Math.min(cw - 6, 120), 16), hOf = a => 2 * r + 8 + lines(a).length * 19 + 8, cols = cn.map(k => D.areas.filter(a => near(D, a.n).length === k).sort((a, b) => left(D, b.l) - left(D, a.l) || b.l.length - a.l.length)), H = Math.max(S ? 470 : 480, ...cols.map(c => c.reduce((s, a) => s + hOf(a), 0) + 20)), y0 = 44, P = {}; let s = "";
    cols.forEach((c, i) => { const ys = c.map(a => 12 + r + (1 - Math.sqrt(left(D, a.l) / mx)) * (H - 2 * r - 50)); for (let k = 1; k < c.length; k++) ys[k] = Math.max(ys[k], ys[k - 1] + hOf(c[k - 1])); for (let k = c.length - 1, lim = H - r - 6 - (c.length ? lines(c.at(-1)).length * 19 : 0); k >= 0; k--) { ys[k] = Math.min(ys[k], lim); lim = ys[k] - (k ? hOf(c[k - 1]) : 0); } c.forEach((a, k) => P[a.n] = [lg + (i + .5) * cw, y0 + ys[k]]); });
    cn.forEach((k, i) => s += box(lg + i * cw + 3, y0 - 6, cw - 6, H + 12, i % 2 ? "fb" : "fc", 12)); 
    D.links.forEach(l => { const [x1, y1] = P[l.a], [x2, y2] = P[l.b], d = Math.hypot(x2 - x1, y2 - y1), sm = Math.abs(x1 - x2) < 2, pth = sm ? `M${n1(x1 + r * .8)},${n1(y1)}Q${n1(x1 + cw * .42)},${n1((y1 + y2) / 2)} ${n1(x2 + r * .8)},${n1(y2)}` : bend([x1, y1], [x2, y2], r, P) ? `M${n1(x1)},${n1(y1)}Q${n1((x1 + x2) / 2)},${n1((y1 + y2) / 2 - r * 4.4)} ${n1(x2)},${n1(y2)}` : `M${n1(x1)},${n1(y1)}L${n1(x2)},${n1(y2)}`; s += tapL(D, l, `<path d="${pth}" class="lhit"/><path d="${pth}" class="thin m"/>`); });
    D.areas.forEach(a => { const [x, y] = P[a.n], e = left(D, a.l), nr = !a.l.length; s += tapA(D, a, box(x - cw / 2 + 4, y - r, cw - 8, hOf(a) - 6) + `<circle cx="${n1(x)}" cy="${n1(y)}" r="${r}" class="fb"/><circle cx="${n1(x)}" cy="${n1(y)}" r="${r - 1.5}" class="m ${nr ? "fc nil" : e ? "fq em" : "fl eu"} ${a.p ? "pk" : ""}"/>` + (nr ? "" : T(x, y + 6.5, e, "mid b", PZ(S ? 18 : 21))) + lines(a).map((q, i) => T(x, y + r + 19 + i * 19, q, "mid b halo")).join("")); });
    s += cn.map((k, i) => T(lg + (i + .5) * cw, 24, k ? S ? `${k}곳` : `${k}곳과 이어짐` : S ? "혼자" : "혼자 있음", "mid b")).join("") + (S ? "" : VT(14, y0 + 16, "많이빔", 16, "t2") + T(14, y0 + H - 6, "참", "mid t2"));
    return svg(W, H + y0 + 10, s, `${D.title} 우선순위`);
  },
  key: D => `<p class="ckey"><span><svg width="24" height="24" aria-hidden="true"><circle cx="12" cy="12" r="10.5" class="fq em"/><text x="12" y="17" class="mid b s15">5</text></svg>숫자는 아직 못 지키는 규칙 수, 위로 갈수록 많음</span><span><svg width="24" height="24" aria-hidden="true"><circle cx="12" cy="12" r="10.5" class="fl eu"/></svg>모두 지킴</span>${D.areas.some(a => !a.l.length) ? `<span><svg width="24" height="24" aria-hidden="true"><circle cx="12" cy="12" r="10.5" class="fc nil"/></svg>찾은 규칙 없음</span>` : ""}</p>`};
// 직접 채우기: 규칙을 더했다고 치고 비율과 그림이 어떻게 바뀌는지 본다
const Fill = {
  by: "todo",
  draw(D, W) {
    const c = sum(D, D.rules), now = c.sure + c.est, R = c.n > 100 ? 12 : 15, old = $("#cnow") ? [$("#cnow").style.width, $("#cadd").style.width] : null, w = [`${100 * now / c.n}%`, `${100 * c.add / c.n}%`], two = W >= 820, gw = two ? 400 : W, area = this.by === "area";
    const lots = area ? D.areas.filter(a => a.l.some(r => r.g !== "f")).map(a => ({k: a.n, t: a.ko, p: "", l: a.l.filter(r => r.g !== "f")})).sort((a, b) => b.l.length - a.l.length) : ["a", "c", "n", "d"].map(k => ({k, t: TODO[k][0], p: TODO[k][1], l: D.rules.filter(r => r.todo === k)})).filter(o => o.l.length);
    this.old = old && w; return `<h2>${c.add ? `${N(c.add, "더해 본 규칙", D.rules.filter(r => D.add.has(r.i)))}개를 더하면 ${pct(now, c.n)}%에서 ${pct(c.f, c.n)}%가 돼요` : `지금은 ${N(c.n, "업무 규칙 전체", D.rules)}개 중 ${N(now, "테스트가 지키는 규칙", D.rules.filter(r => r.g === "f"))}개, ${pct(now, c.n)}%예요`}</h2><p class="lead">규칙을 누르면 테스트를 더했다고 치고 그림이 함께 차요.</p>
<div class="cstick"><div class="cbig"><b>${pct(c.f, c.n)}%</b><span>${c.f} / ${c.n}</span><button class="btn" data-cm="clear:1" ${c.add ? "" : "disabled"}>처음으로</button></div><div class="cmeter" role="img" aria-label="지킨 규칙 ${now}개, 더한 규칙 ${c.add}개"><i id="cnow" style="width:${old ? old[0] : w[0]}"></i><i id="cadd" style="width:${old ? old[1] : w[1]};${c.add ? "" : "box-shadow:none"}"></i></div></div>
<div class="${two ? "cduo" : ""}"><div class="cside"><a class="btn" href="${addr(last)}">‹ ${NAME[last]}</a><div class="cstage">${two ? V[last].pic(D, gw, true) : Graph.picture(D, gw, Graph.size(D, gw, true), "pour", true)}</div>${two ? "" : `<p class="mut sm">도메인을 누르면 그 도메인이 모두 차요.</p>`}</div>
<div><div>${seg("by", [["todo", "할 일로 묶기"], ["area", "도메인으로 묶기"]], this.by)}</div><p class="ckey">${KEYDOT(D)}</p><div class="clots">` + lots.map(o => { const on = o.l.filter(r => D.add.has(r.i)).length, all = on === o.l.length;
      return `<div class="clot" id="lot-${esc(o.k)}"><h3>${esc(o.t)} <span class="mut">${o.l.length}개</span></h3>${o.p ? `<p>${o.p}</p>` : ""}<div class="cdots">${o.l.map(r => `<button class="cg" data-r="${r.i}" data-t="1" aria-pressed="${D.add.has(r.i)}" aria-label="${esc(say(D, r))}">${rdot(D, r, R)}</button>`).join("")}</div><button class="btn" data-cm="lot:${esc(o.k)}" aria-pressed="${all}">${all ? "모두 빼기" : `모두 더하기 (+${pct(now + new Set([...D.add, ...o.l.map(r => r.i)]).size, c.n) - pct(c.f, c.n)}%p)`}</button></div>`; }).join("") + `</div><p class="mut" style="margin-top:8px">더한 규칙을 테스트가 모두 구분해서 확인한다고 친 값이에요.</p></div></div>`;
  }
};

/* ---------- 탭 ---------- */
// 주소: #p-<과제>--map 도메인 그래프, -ripple 파급 물결, -rank 우선순위, -fill 직접 채우기, -d-<도메인> 도메인 하나, -r<번호> 규칙 하나
const NAME = {graph: "도메인 그래프", ripple: "파급 물결", rank: "우선순위", fill: "직접 채우기"};
const cur = {p: null, D: null, v: "graph", area: "", sel: null}, mine = r => cur.D.rules[r]; let last = "graph", sets = [], el = null;
const addr = v => `#p-${cur.p.n}--map${v === "graph" ? "" : "-" + v}`;
// 글 속의 숫자: 누르면 그 규칙들이 열린다
const N = (n, t, l) => `<span class="cn" role="button" tabindex="0" data-cm="set:${sets.push({t, l}) - 1}">${nf(n)}</span>`;
const added = D => D.add.size ? `<p class="cadded">${dot("n", 0, 11, 1)}<span>${N(D.add.size, "더해 본 규칙", D.rules.filter(r => D.add.has(r.i)))}개를 더해 본 그림이에요</span><button class="btn" data-cm="clear:1">되돌리기</button></p>` : "";
const commit = (D, s) => ext(`https://github.com/${D.repo}/commit/${s}`, s.slice(0, 7));
const notes = D => `<p class="src">${daytime(D.t)}에 나온 결과이고, ${commit(D, D.sha)} 커밋의 코드를 읽었어요.${D.rules.some(r => r.g === "f" && r.st) ? ` 지키는 ${N(D.rules.filter(r => r.g === "f").length, "테스트가 지키는 규칙", D.rules.filter(r => r.g === "f"))}개 중 ${N(D.rules.filter(r => r.g === "f" && r.st).length, "추정으로 지킨다고 본 규칙", D.rules.filter(r => r.g === "f" && r.st))}개는 추정이에요.` : ""}</p>
<details class="cdef"><summary>이 숫자를 믿기 전에</summary><ul>
<li>업무 규칙은 코드에서 요청을 거절하거나 오류를 돌려주는 조건이에요. 테스트가 그 규칙을 다른 규칙과 구분해서 확인했을 때만 지키는 것으로 세요.</li>
${V[cur.v]?.weak ? `<li>${V[cur.v].weak}</li>` : ""}
${D.mode === "exec" ? `<li>점무늬와 규칙 가운데의 작은 점은 추정이에요. 그 규칙에 실제로 걸렸는지를 테스트별 커버리지로 확인하지 못했어요.</li><li>도메인과 관계는 온톨로지 그래프에서 가져왔어요. ${commit(D, D.onto)} 커밋의 결과이고, 규칙을 읽은 커밋과 업무 코드가 같은 것을 확인했어요.</li>` : `<li>이 서비스에는 테스트가 하나도 없어서 모두 비어 있어요. 온톨로지 결과도 없어 도메인 관계는 소스에서 읽었어요.</li>`}
<li>규칙이 어느 도메인에 속하는지는 도구의 짐작이에요. 까닭은 규칙을 누르면 나와요.</li>
${D.missed.length ? `<li>화면 입력을 거절하는 코드 ${D.missed.length}곳은 도구가 규칙으로 세지 않아 그림에 없어요: ${D.missed.map(([f, l]) => ext(url(D, f, l), `${base(f)} ${l}`)).join(", ")}</li>` : ""}
<li>한글 이름은 읽기 쉽게 붙인 거예요. 도구가 낸 결과에는 영어 문구와 조건식만 있어요.</li></ul></details>`;

const sheet = h => { openSheet(`<div class="cm">${h}</div>`); $("#sheet .cm").onclick = act; };
const list = (t, p, l, src) => { const c = sum(cur.D, l); sheet(`<h2>${esc(t)}</h2><p class="mut">${esc(p)}${l.length ? ` ${c.n}개 중 ${c.f}개를 지켜요.` : ""}</p>${src || ""}${rows(cur.D, bad1st(l))}`); };
const rule = r => { const D = cur.D, add = D.add.has(r.i); if (cur.area === r.a) { cur.sel = {r}; show(); }
  sheet(`<p class="mut">${esc(D.ko[r.a])}</p><h2>${esc(r.ko)}</h2><div class="cst">${rdot(D, r, 17)}<div>${add ? "더해 봄" : GN[r.g] + (r.st ? " (추정)" : "")}<small>${RAW[r.v]}</small></div></div>
${r.todo ? `<p><b>${TODO[r.todo][0]}:</b> ${TODO[r.todo][1]}</p><button class="btn" style="margin-top:12px" data-cm="one:${r.i}">${add ? "더한 것 빼기" : "더해 보기"}</button>` : ""}<dl>
<div><dt>규칙이 있는 곳</dt><dd>${ext(url(D, r.f, r.l), `${esc(base(r.f))} ${r.l}번째 줄`)}</dd></div>${r.q ? `<div><dt>조건</dt><dd><code>${esc(r.q)}</code></dd></div>` : ""}
<div><dt>응답</dt><dd>${r.s}${r.m ? `, ${esc(r.m)}` : ""}<br><span class="mut">${DIST[r.d]}</span></dd></div>
<div><dt>API</dt><dd>${r.e.length ? `<ul>${r.e.map(i => `<li>${ext(D.esrc[D.eps[i]] ? url(D, ...D.esrc[D.eps[i]]) : "", `<code>${esc(D.eps[i])}</code>`)}</li>`).join("")}</ul>` : "도구가 이어진 API를 찾지 못했어요."}</dd></div>
<div><dt>테스트</dt><dd>${r.ev.length ? `<ul>${r.ev.map(e => { const t = D.tests[e.t]; return `<li>${ext(t.f ? url(D, t.f, e.l || t.l) : "", esc(t.ko))}<br><span class="mut">${e.x ? "확인한 것: " + esc(e.x) : "확인한 것 없음"}</span></li>`; }).join("")}</ul>` : "없음"}</dd></div>
${r.c.length ? `<div><dt>규칙이 보는 값</dt><dd>${r.keys.map(k => esc(fko(k))).join(", ")}<br><code>${r.c.map(esc).join(", ")}</code></dd></div>` : ""}
<div><dt>${esc(D.ko[r.a])} 도메인으로 묶은 까닭 (짐작)</dt><dd>${WHY[r.w]}${r.u.length ? `. ${r.u.map(u => esc(D.ko[u])).join(", ")}도 함께 써요` : ""}</dd></div></dl>`); };
const toggle = l => { const D = cur.D, t = l.filter(r => r.g !== "f"), all = t.every(r => D.add.has(r.i)); t.forEach(r => all ? D.add.delete(r.i) : D.add.add(r.i)); show(); };
const on = (a, b) => { const D = cur.D;
  if (a === "clear") { D.add.clear(); return show(); }
  if (a === "dom") { location.hash = `${addr("graph")}-d-${b}`; return; }
  if (a === "rip") { V.ripple.c[D.key] = b; return show(); }
  if (a === "tofill") { Fill.by = "area"; Fill.to = b; location.hash = addr("fill"); return; }
  if (a === "pour") return toggle(area(D, b).l);
  if (a === "lot") return toggle(D.rules.filter(r => (Fill.by === "area" ? r.a : r.todo) === b));
  if (a === "by") { Fill.by = b; return show(); }
  if (a === "one") { toggle([D.rules[b]]); return rule(D.rules[b]); }
  if (a === "link") { const x = D.links[b]; return list(`${josa(D.ko[x.a], "과", "와")} ${D.ko[x.b]}`, `${x.ko} 관계예요. ${x.l.length ? "두 도메인을 함께 쓰는 규칙" : "두 도메인을 함께 쓰는 규칙은 없어요."}`, x.l); }
  if (a === "set") { const x = sets[b]; return list(x.t, "", x.l); }
  if (a === "sat") { const s = Detail.sats(D, cur.area)[b]; cur.sel = {s: +b}; show(); return list(s.t, s.kind === "e" ? "이 API에 걸린 규칙" : "이 값을 보는 규칙", s.touch, s.src); } };
const act = e => { const t = e.target.closest?.("[data-cm],[data-r]"); if (!t) return false; const d = t.dataset; if (d.cm) { const [a, ...b] = d.cm.split(":"); on(a, b.join(":")); } else if (d.t) toggle([mine(d.r)]); else rule(mine(d.r)); return true; };

// 그림만 다시 그린다. 누른 것에 있던 초점을 지킨다.
const show = first => { if (!el?.isConnected) return; const D = cur.D, W = el.clientWidth || width() - (innerWidth <= 700 ? 30 : 42), S = W < 640, f = document.activeElement?.closest?.("#cmap") && document.activeElement.dataset, q = f?.cm ? `[data-cm="${CSS.escape(f.cm)}"]` : f?.r ? `[data-r="${f.r}"]` : null; sets = []; el.style.setProperty("--head", getComputedStyle($("#top")).position === "sticky" ? $("#top").offsetHeight + "px" : "0px");
  const v = V[cur.v]; el.classList.toggle("cstill", !first);
  el.innerHTML = cur.area ? Detail.draw(D, W) : cur.v === "fill" ? Fill.draw(D, W) : `<h2>${v.head(D)}</h2><p class="lead">${v.ask}</p>${added(D)}<div class="cstage">${v.pic(D, W, S)}</div>${v.key(D)}`;
  el.innerHTML = (D.part ? `<p class="mut cpart">${esc(D.part)}</p>` : "") + el.innerHTML + notes(D); pour();
  if (cur.v === "fill" && Fill.old) { const w = Fill.old; requestAnimationFrame(() => { if ($("#cnow")) { $("#cnow").style.width = w[0]; $("#cadd").style.width = w[1]; } }); }
  if (!first && q) $("#cmap " + q)?.focus({preventScroll: true}); };
const at = sub => { const m = /^(?:(ripple|rank|fill)|d-(.+)|r(\d+))?$/.exec(sub || ""), D = cur.D, r = m?.[3] && D?.rules[m[3]]; cur.sel = null; cur.v = m?.[1] || "graph"; cur.area = r ? r.a : m?.[2] && D && area(D, m[2]) ? m[2] : ""; if (V[cur.v] && !cur.area) last = cur.v; return r; };
return {get, names: () => Object.keys(COVER.projects),
  draw(p, sub) { if (cur.p !== p) last = "graph"; cur.p = p; const D = cur.D = get(p.n), old = D && !Period.has(D.t);
    if (!D || old) return `<div class="blank"><h2>${old ? "이 기간에 업무 규칙 결과가 없어요" : "업무 규칙 결과가 없어요"}</h2><p class="mut">${old ? `마지막 결과는 ${day(D.t)}에 나왔어요.` : `업무 규칙을 아직 재지 않은 과제예요. 지금은 ${this.names().map(n => `<a href="#p-${n}--map">${esc(n)}</a>`).join("와 ")}에만 있어요.`}</p>${old ? askAll : ""}</div>`;
    this.r = at(sub); return `<div class="panel cm"><nav class="seg" aria-label="보는 방식">${Object.entries(NAME).map(([k, n]) => `<a href="${addr(k)}"${!cur.area && k === cur.v ? ' aria-current="page"' : ""}>${n}</a>`).join("")}</nav><div id="cmap"></div></div>`; },
  after() { el = $("#cmap"); if (!el) return; el.onclick = act; el.onkeydown = e => { if ((e.key === "Enter" || e.key === " ") && e.target.matches("svg *,.cn") && act(e)) e.preventDefault(); }; show(true);
    if (Fill.to && cur.v === "fill") { const b = Fill.to; Fill.to = ""; setTimeout(() => $(`#lot-${CSS.escape(b)}`)?.scrollIntoView({block: "center"}), 60); } if (this.r) { const r = this.r; this.r = null; rule(r); } }};
})();
