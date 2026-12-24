// jsdom으로 열 페이지를 폭 360, 390, 700, 1280에서 두 데이터로 모두 열어, 그려진 표시와 제목의 숫자를 data.js 원본과 견주고 모든 버튼을 한 번씩 누른다.
// jsdom이 있는 폴더에서 실행. OUT을 주면 정지 화면용 HTML을 남긴다.
import {createRequire} from "module"; import fs from "fs"; import path from "path"; import {fileURLToPath} from "url";
const req = createRequire(process.cwd() + "/"), {JSDOM, VirtualConsole} = req("jsdom"), site = path.dirname(fileURLToPath(import.meta.url)) + "/../site/", OUT = process.env.OUT;
const RAW = JSON.parse(fs.readFileSync(site + "data.js", "utf8").replace(/^[^\n]*\nconst DATA=/, "").replace(/;\s*$/, "")); let bad = 0, n = 0; const ok = (c, m) => { n++; if (!c) { bad++; if (bad < 60) console.log("FAIL", m); } };
// 앱 코드와 따로 센 값
const REF = RAW.map(D => { const A = D.apis.map(a => { const u = a.o.some(o => o.y === null), h = a.o.filter(o => o.y === true).length; return {u, h, n: a.o.length, st: u ? "x" : h === 0 ? "n" : h === a.o.length ? "f" : "p", pct: Math.round(h / a.o.length * 100)}; }), k = A.filter(a => !a.u);
  return {A, all: A.length, known: k.length, hit: k.filter(a => a.h).length, none: k.filter(a => !a.h).length, full: k.filter(a => a.st === "f").length, h: k.reduce((s, a) => s + a.h, 0), n: k.reduce((s, a) => s + a.n, 0)}; });
const html = fs.readFileSync(site + "index.html", "utf8");
for (const vw of [360, 390, 700, 1280]) {
  const errs = [], vc = new VirtualConsole(); vc.on("jsdomError", e => errs.push(e.message + (e.detail?.stack || "").slice(0, 300))); vc.on("error", e => errs.push(String(e)));
  const d = new JSDOM(html.replace(/<script src="\.\/(.*?)"><\/script>/g, (_, f) => `<script>${fs.readFileSync(site + f, "utf8")}</script>`).replace(/<link rel="stylesheet".*?>/, "").replace("<script>App.start()</script>", ""), {runScripts: "dangerously", pretendToBeVisual: true, url: "https://example.test/", virtualConsole: vc});
  const w = d.window; Object.defineProperty(w.document.documentElement, "clientWidth", {value: vw}); w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = () => {}; w.innerWidth = vw; w.CSS ??= {}; w.CSS.escape ??= s => s.replace(/["\\]/g, "\\$&");
  w.eval("window.App=App;App.start()"); const D = w.document, $$ = (s, r = D) => [...r.querySelectorAll(s)], click = x => x?.dispatchEvent(new w.MouseEvent("click", {bubbles: true}));
  const snap = s => { if (OUT) fs.writeFileSync(`${OUT}/${s}-${vw}.html`, D.documentElement.outerHTML); };
  for (const ds of [0, 1]) { const R = REF[ds];
    w.location.hash = ""; w.App.ds = ds; w.App.route(); snap("home" + ds); ok($$(".cards a").length === 10, "home cards");
    for (const v of w.App.views) {
      w.App.ds = ds; w.location.hash = "#" + v.id; w.App.route(); const at = `${v.id} ds${ds} w${vw}`; snap(v.id + ds);
      const f = D.querySelector(".sum").textContent.match(/\d+/g).map(Number); ok(f[0] === R.known && f[1] === R.hit && f[2] === R.n && f[3] === R.h && f[4] === Math.round(100 * R.h / R.n), at + " footer " + f);
      if (v.id === "tree") click(D.querySelector('[data-do="all:0"]')); if (v.id === "cells") click(D.querySelector('[data-do="more"]'));
      const m = $$("#stage [data-a]"), have = new Map(m.map(x => [+x.dataset.a, x]));
      R.A.forEach((a, i) => { if (v.id === "fill" && a.u) return; ok(have.has(i), `${at} api not drawn ${i}`); });
      if (!["cells", "fill"].includes(v.id)) { ok(m.length === R.all, `${at} drawn ${m.length}/${R.all}`); m.forEach(x => { const a = R.A[x.dataset.a], c = [x, ...x.querySelectorAll("*")].map(y => y.getAttribute("class") || "").join(" "), t = x.textContent;
        const isN = /\bfn\b|\btile n\b/.test(c), isX = /\bfx\b|\btile x\b/.test(c); ok(isN === (a.st === "n") && isX === (a.st === "x"), `${at} state ${x.dataset.a} ${c}`); const p = t.match(/(\d+)%/); if (p && a.st !== "x" && a.st !== "n") ok(+p[1] === a.pct, `${at} pct ${t} ${a.pct}`);
        const r = x.querySelector(".R"); if (r) { const g = r.getAttribute("d"); if (a.st === "f") ok(r.tagName === "circle", at + " full ring"); else { const q = g.match(/M([-\d.]+),([-\d.]+)A([\d.]+),[\d.]+ 0 (\d) 1 ([-\d.]+),([-\d.]+)/).slice(1).map(Number), cy = q[1] + q[2]; let an = Math.atan2(q[4] - q[0], cy - q[5]); if (an < 0) an += 2 * Math.PI; ok(Math.abs(an / 2 / Math.PI - a.h / a.n) < .02, `${at} ring angle ${an / 2 / Math.PI} vs ${a.h / a.n}`); } }
        if (v.id === "area") { const q = a.h / a.n, z = a.st === "n" ? "fn" : a.st === "x" ? "fx" : q < .395 ? "q1" : q < .695 ? "q2" : q < 1 ? "q3" : "q5"; ok(new RegExp(`\\b${z}\\b`).test(c), `${at} color ${c} ${q}`); }
        if (v.id === "wall") ok(x.style.getPropertyValue("--p") === (a.u ? 0 : a.pct) + "%", at + " height"); }); }
      if (["cells", "fill"].includes(v.id)) { const o = $$("#stage [data-o]"), base = o.filter(x => x.classList.contains("f")).length; ok(o.length === (v.id === "fill" ? R.n : R.A.reduce((s, a) => s + a.n, 0)), at + " cells " + o.length); ok(base === R.h, at + " covered cells " + base); }
      if (v.id === "gate") { const t = $$("#stage text").map(x => x.textContent), c = t.filter(x => /^\d+개$/.test(x)).map(x => parseInt(x)), O = RAW[ds].apis.filter((a, i) => !R.A[i].u), g1 = O.filter(a => a.o.some(o => o.y)), g2 = g1.filter(a => a.o.some(o => o.y && o.k === "ok")), g3 = g2.filter(a => a.o.some(o => o.y && o.k === "no") || a.o.every(o => o.k === "ok")), g4 = g3.filter(a => a.o.every(o => o.y)), want = [O, g1, g2, g3, g4].map(x => x.length); ok(want.join() === c.join(), `${at} gates ${c} want ${want}`); if (vw === 360) console.log(at, want.join(" > ")); }
      if (v.id === "dist") for (const g of [20, 40, 60, 80, 100]) { v.input("goal", g); const b = $$(".tri b").map(x => +x.textContent), y = R.A.filter(a => !a.u && a.h / a.n >= g / 100 - 1e-9).length; ok(b[0] === y && b[1] === R.known - y, `${at} goal ${g} ${b}`); }
      if (v.id === "fill") for (const how of ["low", "near", "ok"]) { click(D.querySelector(`[data-do="how:${how}"]`)); for (const q of [0, 7, R.n - R.h]) { v.input("many", q); const t = ["v1", "v2", "v3"].map(x => parseInt(D.getElementById(x).textContent)), add = $$("#stage [data-o].add").length; ok(add === q && t[0] === Math.round(100 * (R.h + q) / R.n), `${at} ${how} ${q} ${t} ${add}`); if (q === 0) ok(t[1] === R.none && t[2] === R.full, at + " start " + t); if (q === R.n - R.h) ok(t[0] === 100 && t[1] === 0 && t[2] === R.known, at + " end " + t); } }
      // 글자가 그림 밖으로 나가거나 14px보다 작지 않은지
      const text = () => $$("#stage svg").forEach(s => { const W = +s.getAttribute("width"), H = +s.getAttribute("height"); ok(W <= Math.min(1180, vw) - 32 + 1, at + " svg wide " + W); $$("text", s).forEach(t => { let ox = 0; for (let g = t.closest("[transform]"); g; g = g.parentElement.closest("[transform]")) { const q = g.getAttribute("transform").match(/translate\(([-\d.]+)/); if (q) ox += +q[1]; } const x = +t.getAttribute("x") + ox, k = t.getAttribute("class") || "", z = +(k.match(/s(\d+)/)?.[1] || 15), l = w.eval("tw")(t.textContent, z) * (/\bb\b/.test(k) ? 1.05 : 1), a = /mid/.test(k) ? x - l / 2 : /end/.test(k) ? x - l : x; ok(a > -3 && a + l < W + 3, `${at} text out: ${t.textContent} ${Math.round(a)}..${Math.round(a + l)} / ${W}`); }); }); text();
      for (const q of [...new Set($$("#stage [data-do],#tools [data-do]").map(x => x.dataset.do))]) { click($$("#main [data-do]").find(y => y.dataset.do === q)); w.App.close(); }
      v.reset?.(w.App.D); w.App.paint(true); $$("#stage [data-a]").slice(0, 400).forEach((x, i) => { if (i % 5 === 0) { click(x); const sh = D.getElementById("sheet"); ok(!sh.hidden && sh.querySelectorAll(".outs li").length === R.A[x.dataset.a].n && sh.querySelectorAll(".outs li.f").length === R.A[x.dataset.a].h, at + " sheet " + x.dataset.a); w.App.close(); } });
      $$("#stage [data-o]").slice(0, 30).forEach(click); w.App.close();
    } }
  ok(!errs.length, `w${vw} errors ` + [...new Set(errs)].slice(0, 5).join(" | ")); w.close();
}
console.log(bad ? `${bad} problems of ${n}` : `all ${n} checks passed`);
