// 시안 10가지를 목업 P01 안에서 열어 확인한다. 브라우저 없이 jsdom으로 돈다(factor-map에서 npm install한 뒤).
//
//   node factor-views/check/check.mjs                  P01의 Component만 떼어 돌린다
//   RUNTIME=dc-runtime.js node .../check.mjs           캔버스의 실제 런타임으로 P01을 통째로 띄운다
//   WIDTHS=360,1280 node .../check.mjs                 폭을 골라 돌린다
//
// 모든 시안과 두 API를 열어 값·테스트·조합의 수와 상태를 factor-map/samples/order-api.json의 계산 결과와 비교하고,
// 글자가 그림 밖으로 나가지 않는지, 버튼을 눌러도 오류가 없는지, 목업의 이동과 뒤로 가기가 맞는지 본다.
import {execFileSync} from "node:child_process";
import fs from "node:fs";
import {createRequire} from "node:module";
import path from "node:path";
import {fileURLToPath} from "node:url";

const MOCKUP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const {JSDOM, VirtualConsole} = createRequire(process.env.MODULES || path.join(MOCKUP, "factor-map/"))("jsdom");
const {RUNTIME, OUT} = process.env, WIDTHS = (process.env.WIDTHS || "360,390,700,1280").split(",").map(Number);
const DERIVE = "import json,sys;sys.path.insert(0,'factor-map');import factormap as f;print(json.dumps(f.derive(json.load(open('factor-map/samples/order-api.json')))))";
const src = JSON.parse(execFileSync("python3", ["-c", DERIVE], {cwd: MOCKUP, maxBuffer: 1e8}));
const html = fs.readFileSync(path.join(MOCKUP, "canvas/project/P01.dc.html"), "utf8");
const wait = ms => new Promise(r => setTimeout(r, ms));
let bad = 0;
const ok = (good, message) => { if (!good) { bad++; console.log("FAIL", message); } };

const raw = {};
src.endpoints.forEach((e, i) => e.factors.forEach(f => f.domain.forEach(v => {
  raw[`${i}|${f.id}|${v.id}`] = {used: v.relevantTests.length > 0, worth: ["catch", "rule"].includes(v.verdict?.cls), unk: !!f.unknownDomain};
})));
const keys = e => Object.keys(raw).filter(k => k.startsWith(e + "|") && !raw[k].unk);
const sum = (e, k) => src.endpoints[e].pairs.reduce((a, p) => a + p[k], 0);
const textWidth = (s, z) => [...s].reduce((a, c) => a + (c.charCodeAt(0) > 0x2e80 ? .92 : /[ .,'·()\-:;|il]/.test(c) ? .31 : /[A-Z0-9_→]/.test(c) ? .64 : .56), 0) * z;

async function boot(vw) {
  const errs = [], vc = new VirtualConsole();
  vc.on("jsdomError", e => errs.push(e.message)); vc.on("error", e => errs.push(String(e)));
  const runtime = RUNTIME ? `<script>${fs.readFileSync(RUNTIME, "utf8").replaceAll("</script", "<\\/script").replaceAll("<!--", "<\\!--")}</script>` : "";
  const page = html.replace('<script src="./support.js"></script>', () => runtime).replace(/<link [^>]*>/g, "");
  const {window: w} = new JSDOM(page, {runScripts: "dangerously", pretendToBeVisual: true, url: "https://example.test/", virtualConsole: vc, beforeParse(w) {
    w.innerWidth = vw - 40; w.fetch = () => Promise.reject(new Error("offline")); w.scrollTo = () => {}; w.Element.prototype.scrollTo = () => {}; w.Element.prototype.scrollIntoView = () => {};
    w.matchMedia = () => ({matches: false, addEventListener() {}, removeEventListener() {}});
  }});
  if (!RUNTIME) w.eval(`class DCLogic {}\n${w.document.querySelector("script[data-dc-script]").textContent}\nconst c = new Component(); c.root = document.querySelector("main.viz"); c.componentDidMount();`);
  for (let i = 0; i < 400 && !w.document.querySelector((RUNTIME ? "#dc-root " : "") + "main.viz [data-view=home]"); i++) await wait(50);
  await wait(200);
  return {w, errs, root: [...w.document.querySelectorAll("main.viz")].at(-1)};
}

async function checkMoves({w, root}, click, shown) {
  ok(shown() === "home", "starts at home, not " + shown());
  click(root.querySelector("[data-view=home] [data-go=views]")); await wait(60);
  ok(shown() === "views", "entry button opens the list, not " + shown());
  const D = root.querySelector("[data-view=views] [data-fviews] > div").shadowRoot;
  ok(D.querySelectorAll(".cards a").length === 10, "list cards");
  click(D.querySelectorAll(".cards a")[3]); await wait(60);
  ok(shown() === "views/gate" && D.querySelector("#nav [aria-current]").textContent === "4", "card opens its view: " + shown());
  click(D.querySelectorAll(".pn a")[1]); await wait(60); ok(shown() === "views/ruler", "next button: " + shown());
  click(root.querySelector('[data-view="views/ruler"] [data-back]')); await wait(150); ok(shown() === "views/gate", "back button: " + shown());
  w.history.back(); await wait(150); ok(shown() === "views" && D.querySelectorAll(".cards a").length === 10, "browser back to the list: " + shown());
  w.history.back(); await wait(150); ok(shown() === "home", "browser back to home: " + shown());
  click(root.querySelector('[data-view=home] [data-go="factor/order-api"]')); await wait(80); ok(shown() === "factor/order-api", "factor map still opens: " + shown());
  return D;
}

// 고른 화면: 노선도(기본)·관문·꽃잎과, 늘 둘째 탭에 있는 직접 조합
async function checkChosen({w, root}, D, click, shown, save) {
  const $ = s => D.querySelector(s), tabs = () => [...D.querySelectorAll("#nav a")].map(a => a.textContent + (a.hasAttribute("aria-current") ? "*" : "")).join(), kinds = () => [...D.querySelectorAll(".head .seg a")].map(a => a.textContent + (a.hasAttribute("aria-current") ? "*" : "")).join();
  w.location.hash = "#/"; await wait(60); click(root.querySelector('[data-view=home] [data-go="factors"]')); await wait(60);
  ok(shown() === "factors" && tabs() === "조합 보기*,직접 조합" && kinds() === "노선도*,관문,꽃잎", `chosen screen opens on 노선도: ${shown()} ${tabs()} ${kinds()}`); save("chosen-line");
  for (const [n, name] of [[1, "gate"], [2, "petal"]]) {
    click(D.querySelectorAll(".head .seg a")[n]); await wait(60); ok(shown() === "factors/" + name && tabs() === "조합 보기*,직접 조합", `${name}: ${shown()} ${tabs()}`);
    click(D.querySelectorAll("#nav a")[1]); await wait(60); ok(shown() === "factors/mix" && tabs() === "조합 보기,직접 조합*" && D.querySelectorAll(".mix select").length > 5, `mix next to ${name}: ${shown()} ${tabs()}`);
    click(D.querySelectorAll("#nav a")[0]); await wait(60); ok(shown() === "factors/" + name, `first tab returns to ${name}: ${shown()}`);
  }
  w.history.back(); await wait(150); ok(shown() === "factors/mix", "back across tabs: " + shown());
  w.history.back(); await wait(150); ok(shown() === "factors/petal", "back again: " + shown());
  for (const [api, line] of [[0, 4], [1, 5], [0, 43]]) {
    w.location.hash = "#/factors/line"; await wait(60); click($(`[data-do="ep:${api}"]`)); while (!$("#cap").textContent.includes(` ${line + 1} / `) && !$("#cap").textContent.includes(`›${line + 1} / `)) click($('[data-do="go:1"]'));
    const name = src.endpoints[api].tests[line].name; click($('[data-do^="tmix:"]')); await wait(80);
    ok(shown() === "factors/mix" && $(".cap h2").textContent === "같은 테스트가 있습니다" && $(".cap [data-t]"), `test ${name} carried to mix: ${$(".cap h2")?.textContent}`); if (api === 0 && line === 4) save("chosen-mix");
    click($(".cap [data-t]")); click($('[data-do^="tline:"]')); await wait(80); ok(shown() === "factors/line" && $("#cap b").textContent, "mix test shown on the line map: " + shown());
  }
  w.location.hash = "#/factors/gate"; await wait(60); save("chosen-gate"); click($('[data-v="0|amount|decimal"]')); click($('[data-do^="vmix:"]')); await wait(80);
  ok(shown() === "factors/mix" && $("#mx-amount").value === "decimal" && $(".cap h2").textContent === "같은 테스트가 없습니다", "missing value carried to mix");
  click($('[data-do="ep:1"]')); w.location.hash = "#/views/pair"; await wait(60); ok($("h1").textContent.includes(sum(1, "covered") + "개"), "API choice carries to the comparison");
  click($('[data-do^="pp:20"]')); click($('[data-do="ep:0"]')); w.location.hash = "#/views/mix"; await wait(60); ok($("#mx-amount"), "mix follows the API choice");
  ok(D.querySelectorAll("#nav a").length === 11 && !$('#sheet:not([hidden]) [data-do^="vmix:"]'), "comparison keeps its own numbers");
}

function checkText(svgs, at, wide) {
  svgs.forEach(s => {
    const W = +s.getAttribute("width"); ok(W <= wide + 1, `${at} drawing wider than the page: ${W}`);
    s.querySelectorAll("text").forEach(t => {
      if (t.closest("[transform]")) return;
      const c = t.getAttribute("class") || "", z = /s17/.test(c) ? 17 : /s16/.test(c) ? 16 : /s14/.test(c) ? 14 : 15;
      const l = textWidth(t.textContent, z) * (/\bb\b/.test(c) ? 1.05 : 1), x = +t.getAttribute("x"), a = /mid/.test(c) ? x - l / 2 : /end/.test(c) ? x - l : x;
      ok(a >= -3 && a + l <= W + 3, `${at} text out: ${t.textContent} ${Math.round(a)}..${Math.round(a + l)} / ${W}`);
    });
  });
}

for (const vw of WIDTHS) {
  const page = await boot(vw), {w, errs, root} = page, wide = Math.min(1180, vw - 40);
  const click = x => x.dispatchEvent(new w.MouseEvent("click", {bubbles: true, composed: true, cancelable: true}));
  const shown = () => [...root.querySelectorAll("[data-view]")].filter(x => x.style.display !== "none").map(x => x.dataset.view).join();
  const D = await checkMoves(page, click, shown), $$ = (s, r = D) => [...r.querySelectorAll(s)], S = "#stage ";
  const save = n => { if (OUT) fs.writeFileSync(`${OUT}/${n}-${vw}.html`, D.innerHTML); };
  await checkChosen(page, D, click, shown, save);
  w.location.hash = "#/views"; await wait(40); save("home");
  const ids = $$(".cards a").map(a => a.dataset.nav.split("/")[1]);
  for (const id of ids) for (const ep of ["mirror", "sort"].includes(id) ? [0] : [0, 1]) {
    w.location.hash = "#/views/" + id; await wait(25);
    const both = ["mirror", "sort"].includes(id), at = `${id} api${ep} w${vw}`, want = both ? [...keys(0), ...keys(1)] : keys(ep), E = src.endpoints[ep];
    if (!both) click(D.querySelector(`[data-do="ep:${ep}"]`));
    save(id + ep);
    const marks = $$(S + "[data-v]").map(x => [x.dataset.v, x]), have = new Set(marks.map(x => x[0])), tests = () => new Set($$(S + "svg [data-t]").map(x => x.dataset.t)).size;
    if (["petal", "gate", "ruler", "line", "fill", "mirror"].includes(id)) want.forEach(k => ok(have.has(k), `${at} value not drawn ${k}`));
    if (["target", "sort"].includes(id)) { const gone = want.filter(k => !raw[k].used); ok(gone.length === have.size && gone.every(k => have.has(k)), `${at} missing values ${have.size}/${gone.length}`); }
    marks.forEach(([k, x]) => { const c = [x, ...x.querySelectorAll("*")].map(y => y.getAttribute("class") || "").join(" "), s = raw[k].used ? "u" : raw[k].worth ? "w" : "m"; ok(new RegExp(`(^|\\s)f?${s}(\\s|$)`).test(c), `${at} wrong state ${k} ${c}`); });
    if (["target", "fill"].includes(id)) ok(tests() === E.tests.length, `${at} tests drawn ${tests()}`);
    if (id === "fill") ok(+D.querySelector("#cap .big").textContent.split("/")[0] === want.filter(k => raw[k].used).length, at + " total covered");
    if (id === "gate") ok($$(S + "text").some(t => t.textContent === `끝까지 간 테스트 ${E.tests.filter(t => !t.stop).length}개`), at + " tests that reach the end");
    if (id === "pair") {
      ok($$(S + '[data-do^="pp:"]').length === E.pairs.filter(p => p.feasible).length, at + " pair cells");
      ok(D.querySelector("h1").textContent.includes(`${sum(ep, "feasible")}개 중 ${sum(ep, "covered")}개`), at + " pair total");
      E.pairs.forEach((p, i) => { if (!p.feasible) return; click(D.querySelector(`[data-do="pp:${i}"]`)); const c = $$(S + '[data-do^="cell:"]'), t = c.filter(x => x.querySelector(".fu")); ok(c.length === p.feasible && t.length === p.covered, `${at} ${p.fa}x${p.fb} ${c.length}/${p.feasible} ${t.length}/${p.covered}`); });
    }
    const c = D.querySelector(".sum").textContent.match(/\d+/g).map(Number);
    ok(c.at(-1) === want.filter(k => raw[k].worth).length && c.at(-2) === want.filter(k => !raw[k].used).length && c.at(-3) === want.filter(k => raw[k].used).length, `${at} footer ${c}`);
    checkText($$(S + "svg"), at, wide);
    const n = $$(S + "[data-v]," + S + "[data-t]").length;
    for (let i = 0; i < n; i += Math.ceil(n / 12)) { const x = $$(S + "[data-v]," + S + "[data-t]")[i]; if (x) click(x); }
    ok(!D.querySelector("#sheet").hidden || ["line", "pair"].includes(id), at + " detail opens");
    new Set($$("#main [data-do]").map(x => x.dataset.do).filter(k => !k.startsWith("ep:")).slice(0, 30)).forEach(k => { const x = $$("#main [data-do]").find(y => y.dataset.do === k); if (x) click(x); });
    ["psort:flow", "fmode:file", "only:all", "by:c"].forEach(k => { const x = D.querySelector(`[data-do="${k}"]`); if (x) click(x); });
  }
  w.location.hash = "#/"; await wait(60); ok(shown() === "home", "home at the end");
  ok(!errs.length, `w${vw} errors ` + [...new Set(errs)].slice(0, 5).join(" | "));
  w.close();
}
console.log(bad ? `${bad} problems` : `all checks passed (${RUNTIME ? "canvas runtime" : "component only"}, widths ${WIDTHS.join(", ")})`);
process.exit(bad ? 1 : 0);
