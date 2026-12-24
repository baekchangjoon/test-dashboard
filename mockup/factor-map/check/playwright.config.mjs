import {defineConfig} from "@playwright/test";

export default defineConfig({
  testDir: ".",
  testMatch: "shots.spec.mjs",
  snapshotPathTemplate: "{testDir}/shots/{projectName}/{arg}{ext}",
  expect: {toHaveScreenshot: {maxDiffPixelRatio: 0.002, animations: "disabled"}},
  use: {browserName: "chromium", reducedMotion: "reduce"},
  projects: [
    {name: "desktop-light", use: {viewport: {width: 1440, height: 900}, colorScheme: "light"}},
    {name: "desktop-dark", use: {viewport: {width: 1440, height: 900}, colorScheme: "dark"}},
    {name: "phone", use: {viewport: {width: 390, height: 844}, colorScheme: "light"}},
  ],
});
