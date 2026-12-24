// 화면을 브라우저 없이 띄운다(jsdom). 폭은 흉내만 내므로 실제 글자 폭과 배치는 확인하지 못한다.
import {JSDOM, VirtualConsole} from "jsdom"; import fs from "fs"; import path from "path";
export const SITE = path.resolve(path.dirname(new URL(import.meta.url).pathname), "../site");
export async function open(vw = 1280, hash = "", errors = []) {
  const vc = new VirtualConsole(); vc.on("jsdomError", e => { if (!/Not implemented|Could not load/.test(e.message)) errors.push(e.message + (e.detail?.stack ? "\n" + e.detail.stack.split("\n").slice(0, 3).join("\n") : "")); });
  let h = fs.readFileSync(SITE + "/index.html", "utf8").replace(/<link rel="stylesheet"[^>]*>/g, "").replace(/<script src="\.\/([\w-]+\.js)"><\/script>/g, (_, f) => `<script>${fs.readFileSync(SITE + "/" + f, "utf8").replace(/<\/script/g, "<\\/script")}</script>`);
  const dom = new JSDOM(h, {url: "https://demo.test/" + hash, runScripts: "dangerously", pretendToBeVisual: true, virtualConsole: vc, beforeParse(w) {
    Object.defineProperty(w, "innerWidth", {value: vw}); const pad = vw <= 700 ? 14 : 20, inner = Math.min(1240, vw) - 2 * pad;
    Object.defineProperty(w.HTMLElement.prototype, "clientWidth", {get() { if (this.id === "page") return inner; if (this.id === "map") return inner; if (this.id === "apibox" || this.id === "fbox") return inner - (vw <= 700 ? 30 : 42); if (this.dataset?.plot) { const p = inner - (vw <= 700 ? 30 : 42); return this.closest(".trio") && vw > 1000 ? (p - 36) / 3 : p; } return 0; }});
    w.scrollTo = (x, y) => { w.__y = typeof x === "object" ? x.top : y; }; w.HTMLElement.prototype.scrollIntoView = function () { w.__into = this.id || this.className; }; w.matchMedia = () => ({matches: false}); w.CSS = {escape: s => s.replace(/["\\]/g, "\\$&")};
    w.Element.prototype.scrollIntoView = w.HTMLElement.prototype.scrollIntoView; }});
  await tick(dom.window); return dom.window; }
export const tick = (w, ms = 15) => new Promise(r => setTimeout(r, ms));
export const go = async (w, h) => { w.location.hash = h; await tick(w); };
