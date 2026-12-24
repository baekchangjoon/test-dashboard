// 화면 비교: 실제 브라우저로 샘플을 찍어 기준 그림과 픽셀로 비교한다.
// 글꼴과 운영체제가 다르면 그림도 달라지므로, 기준은 비교할 바로 그 환경(예: CI)에서 만든다.
//   npx playwright test -c check --update-snapshots   기준 만들기
//   npm run shots                                      비교
import {execFileSync} from "node:child_process";
import {mkdtempSync} from "node:fs";
import {tmpdir} from "node:os";
import {dirname, join} from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {expect, test} from "@playwright/test";

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));

for (const sample of ["order-api", "synthetic-library"]) {
  test(`${sample} 화면이 기준과 같다`, async ({page}) => {
    const htmlPath = join(mkdtempSync(join(tmpdir(), "factor-map-shot-")), "map.html");
    execFileSync("python3", [join(ROOT, "render.py"), join(ROOT, "samples", `${sample}.json`), "-o", htmlPath]);
    await page.emulateMedia({reducedMotion: "reduce"});
    await page.goto(pathToFileURL(htmlPath).href);
    await page.evaluate(() => document.fonts.ready);
    await expect(page).toHaveScreenshot(`${sample}.png`, {fullPage: true});
  });
}
