/**
 * Viewport + axe smoke against local `dist/` (python http.server or xtask preview).
 * Usage: BASE_URL=http://127.0.0.1:8765 node smoke.mjs
 */
import { chromium } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const axeSource = fs.readFileSync(
  require.resolve("axe-core/axe.min.js"),
  "utf8",
);

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const outDir = path.join(__dirname, "shots");
fs.mkdirSync(outDir, { recursive: true });

const BASE = process.env.BASE_URL || "http://127.0.0.1:8765";
const routes = ["/", "/download/", "/gallery/", "/docs/", "/faq/", "/donate/", "/posts/"];
const viewports = [
  { name: "m320", width: 320, height: 640 },
  { name: "m390", width: 390, height: 844 },
  { name: "t768", width: 768, height: 1024 },
  { name: "d1024", width: 1024, height: 768 },
  { name: "d1440", width: 1440, height: 900 },
];

const report = { base: BASE, at: new Date().toISOString(), pages: [] };

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext();
const page = await context.newPage();

for (const route of routes) {
  const entry = { route, screenshots: [], axe: null, error: null };
  try {
    await page.goto(BASE + route, { waitUntil: "networkidle", timeout: 30000 });
    for (const vp of viewports) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      const file = `${route.replace(/\//g, "_") || "home"}_${vp.name}.png`;
      const dest = path.join(outDir, file);
      await page.screenshot({ path: dest, fullPage: true });
      entry.screenshots.push(file);
    }
    await page.addScriptTag({ content: axeSource });
    const axe = await page.evaluate(async () => {
      // eslint-disable-next-line no-undef
      const r = await axe.run(document, {
        resultTypes: ["violations"],
        runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
      });
      return {
        violations: r.violations.map((v) => ({
          id: v.id,
          impact: v.impact,
          nodes: v.nodes.length,
          help: v.help,
        })),
      };
    });
    entry.axe = axe;
  } catch (e) {
    entry.error = String(e);
  }
  report.pages.push(entry);
}

await browser.close();
const reportPath = path.join(__dirname, "report.json");
fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
const errors = report.pages.filter((p) => p.error);
const critical = report.pages.flatMap((p) =>
  (p.axe?.violations || []).filter((v) => v.impact === "critical" || v.impact === "serious"),
);
console.log(
  JSON.stringify(
    {
      reportPath,
      pages: report.pages.length,
      errors: errors.length,
      seriousOrCritical: critical.length,
      shots: report.pages.reduce((n, p) => n + p.screenshots.length, 0),
    },
    null,
    2,
  ),
);
if (errors.length) process.exit(1);
if (critical.length > 0) process.exit(2);
process.exit(0);
