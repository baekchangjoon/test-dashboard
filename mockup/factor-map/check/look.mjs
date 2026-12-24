// 모양 검사: 데이터가 달라도 화면의 틀과 부품이 같은지 본다. 브라우저 없이 jsdom으로 돈다.
//
//   npm run look                        기준(look-baseline.json)과 비교
//   npm run look -- --update            (사람만) 템플릿을 일부러 바꾼 뒤 기준을 다시 쓴다
//   npm run look -- my-data.json ...    내 데이터도 함께 검사
//
// 1) 틀: 데이터가 들어가는 칸을 비우면 어떤 데이터든 바이트까지 같아야 한다.
// 2) 부품: 칸 안에 생기는 태그·클래스의 부모-자식 관계가 기준 목록 안에 있어야 한다.
// 3) 스타일: CSS 해시가 기준과 같고, style 속성은 정해 둔 것만 쓴다.
// 4) 조작: 모든 API, 값, 테스트, 조합, 종류 버튼을 눌러 본 뒤에도 1~3이 맞고 오류가 없어야 한다.
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {basename, dirname, join, resolve} from "node:path";
import {fileURLToPath} from "node:url";
import {JSDOM, VirtualConsole} from "jsdom";

const CHECK_DIR = dirname(fileURLToPath(import.meta.url));
const ROOT = dirname(CHECK_DIR);
const BASELINE_PATH = join(CHECK_DIR, "look-baseline.json");
const ALLOWED_STYLE = /^(animation-delay|animation|width|left|top|opacity):/;
const DATA_SLOTS = "[data-el]:not(select[data-el=sort])";

const args = process.argv.slice(2);
const update = args.includes("--update");
const extraFiles = args.filter((arg) => !arg.startsWith("--")).map((file) => resolve(file));

function openPage(dataPath, folder) {
  const htmlPath = join(folder, basename(dataPath) + ".html");
  execFileSync("python3", ["-B", join(ROOT, "render.py"), dataPath, "-o", htmlPath], {stdio: ["ignore", "ignore", "inherit"]});
  const errors = [];
  const virtualConsole = new VirtualConsole();
  virtualConsole.on("jsdomError", (error) => errors.push(error.message));
  const dom = new JSDOM(readFileSync(htmlPath, "utf-8"), {runScripts: "dangerously", pretendToBeVisual: true, virtualConsole});
  return {root: dom.window.document.querySelector("[data-fmap]"), window: dom.window, errors};
}

function frameOf(root) {
  const copy = root.cloneNode(true);
  copy.querySelectorAll(DATA_SLOTS).forEach((slot) => { slot.innerHTML = ""; });
  copy.querySelectorAll("[style],[hidden]").forEach((el) => { el.removeAttribute("style"); el.removeAttribute("hidden"); });
  return copy.outerHTML;
}

const describe = (el) => el.tagName.toLowerCase() + [...el.classList].sort().map((name) => "." + name).join("");

function collectParts(root, parts, badStyles) {
  root.querySelectorAll(DATA_SLOTS).forEach((slot) => {
    slot.querySelectorAll("*").forEach((el) => {
      const parent = el.parentElement === slot ? `(${slot.dataset.el})` : describe(el.parentElement);
      parts.add(`${parent} > ${describe(el)}`);
      (el.getAttribute("style") || "").split(";").filter(Boolean).forEach((rule) => {
        if (!ALLOWED_STYLE.test(rule.trim())) badStyles.add(`${describe(el)} style="${rule}"`);
      });
    });
  });
}

function exercise(page, look) {
  const {root, window} = page;
  const all = (query) => [...root.querySelectorAll(query)];
  const click = (el) => el.dispatchEvent(new window.MouseEvent("click", {bubbles: true, cancelable: true}));
  // 다시 그리면 요소가 바뀌므로 순서 번호로 매번 다시 찾는다.
  const clickEach = (query) => { for (let i = 0; i < all(query).length; i += 1) { click(all(query)[i]); look(); } };
  look();
  for (let ep = 0; ep < all("[data-fm-ep]").length; ep += 1) {
    click(all("[data-fm-ep]")[ep]); look();
    clickEach("[data-el=mapRows] [data-fm-f]");
    clickEach("[data-el=dots] [data-fm-t]");
    all("[data-fm-back]").forEach(click); look();
    clickEach("[data-fm-pa]");
    clickEach("[data-fm-v]");
    const sort = root.querySelector("[data-el=sort]");
    for (const option of sort.options) { sort.value = option.value; sort.dispatchEvent(new window.Event("change", {bubbles: true})); look(); }
  }
}

function inspect(dataPath, folder) {
  const page = openPage(dataPath, folder);
  const parts = new Set(), badStyles = new Set(), frames = new Set();
  exercise(page, () => { frames.add(frameOf(page.root)); collectParts(page.root, parts, badStyles); });
  const css = page.window.document.querySelector('style[data-part="css"]').textContent;
  return {name: basename(dataPath), errors: page.errors, frames, parts, badStyles, css: createHash("sha256").update(css).digest("hex")};
}

const sha = (text) => createHash("sha256").update(text).digest("hex");
const folder = mkdtempSync(join(tmpdir(), "factor-map-look-"));
let failed = false;
const fail = (name, message, details = []) => { failed = true; console.error(`✗ ${name}: ${message}`); [...details].slice(0, 10).forEach((d) => console.error("    " + d)); };

try {
  execFileSync("python3", ["-B", join(CHECK_DIR, "make_edge_data.py"), folder]);
  const files = [join(ROOT, "samples/order-api.json"), join(ROOT, "samples/synthetic-library.json"),
    join(folder, "edge-smallest.json"), join(folder, "edge-longest.json"), ...extraFiles];
  const results = files.map((file) => inspect(file, folder));
  if (update) {
    const parts = [...new Set(results.slice(0, 4).flatMap((r) => [...r.parts]))].sort();
    writeFileSync(BASELINE_PATH, JSON.stringify({frame: sha([...results[0].frames][0]), css: results[0].css, parts}, null, 1) + "\n");
  }
  const baseline = JSON.parse(readFileSync(BASELINE_PATH, "utf-8"));
  const known = new Set(baseline.parts);
  for (const r of results) {
    const before = failed;
    failed = false;
    if (r.errors.length) fail(r.name, "실행 오류", r.errors);
    if (r.frames.size !== 1 || sha([...r.frames][0]) !== baseline.frame) fail(r.name, "틀이 기준과 다르다");
    if (r.css !== baseline.css) fail(r.name, "CSS가 기준과 다르다");
    const unknown = [...r.parts].filter((part) => !known.has(part));
    if (unknown.length) fail(r.name, "기준에 없는 부품", unknown);
    if (r.badStyles.size) fail(r.name, "허용하지 않은 style", r.badStyles);
    if (!failed) console.log(`✓ ${r.name}: 틀 같음, 부품 ${r.parts.size}종 모두 기준 안, 오류 없음`);
    failed = failed || before;
  }
} finally {
  rmSync(folder, {recursive: true, force: true});
}
process.exit(failed ? 1 : 0);
