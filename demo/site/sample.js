// 예시 값. 아직 기록이 없는 칸이 채워지면 어떤 모양인지 보여 줄 때만 쓴다. 첫 페이지와 트리맵의 상태에는 쓰지 않는다.
// 과제 이름으로 정한 난수라 열 때마다 같은 값이 나온다. 화면에는 빗금과 "예시"를 붙인다.
const Sample = {on: false,
  rnd(name) { let h = 2166136261; for (const c of name) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return () => { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); return ((h ^= h >>> 16) >>> 0) / 4294967296; }; },
  // 주마다 한 점씩 12개. 보는 기간 안에 넣는다.
  times(n = 12) { const b = Math.min(TD.asof, Period.b), a = Period.k === "all" ? b - 84 * 86400 : Math.max(Period.a, b - 84 * 86400); return Array.from({length: n}, (_, i) => a + (b - a) * (i + .7) / n); },
  tests(p, k) { const r = this.rnd(p.n + k), n = Math.round({unit: 120, api: 40, e2e: 24}[k] * (.5 + r())), L = 52 + r() * 25, B = L - 8 - r() * 14;
    return this.times().map((t, i, a) => { const f = r() < .3 ? Math.ceil(r() * 3) : 0, m = Math.round(n * (.8 + .2 * i / a.length)); return {t, s: f ? 0 : 1, p: m - f, n: m, m: "건", l: n1(L + i * .9 + r() * 2), b: n1(B + i * .8 + r() * 2), ex: 1}; }); },
  sonar(p, z = "") { const r = this.rnd(p.n + "sonar" + z), k = z ? .12 : 1, b = Math.round(6 * r() * k), v = Math.round(9 * r() * k), s = Math.round((40 + 90 * r()) * k); return {g: b + v < (z ? 1 : 9) ? 1 : 0, bug: b, vul: v, sm: s, cov: n1(55 + r() * 35), ex: 1}; },
  sonarSeries(p) { const e = this.sonar(p), r = this.rnd(p.n + "ss"); return this.times().map((t, i, a) => { const k = 1 + (a.length - 1 - i) * .06; return {t, bug: Math.round(e.bug * k + r()), vul: Math.round(e.vul * k + r()), sm: Math.round(e.sm * k + r() * 6), g: i > 3 ? 1 : 0, ex: 1}; }); },
  hot(p) { const r = this.rnd(p.n + "hot"); return {unit: "파일", ex: 1, l: ["OrderService", "PaymentClient", "CouponPolicy", "OrderController", "StockRepository"].map((n, i) => [n + ".java", n1(90 / (i + 1) + r() * 8), null, `변경 ${Math.round(18 / (i + 1)) + 2}회`])}; },
  tia(p) { const r = this.rnd(p.n + "tia"), idx = 60 + Math.round(r() * 140), det = Math.round(idx * (.08 + r() * .15)), con = Math.round(idx * r() * .1); return {idx, det, con, sel: det + con, ex: 1}; },
  mx(p) { const r = this.rnd(p.n + "mx"), o = {}; ["BUG", "VULNERABILITY", "CODE_SMELL"].forEach(t => ["BLOCKER", "CRITICAL", "MAJOR", "MINOR", "INFO"].forEach((s, i) => { const v = Math.round(r() * [1, 3, 14, 18, 4][i] * (t === "CODE_SMELL" ? 1.4 : .25)); if (v) o[t + "/" + s] = v; })); return o; }
};
