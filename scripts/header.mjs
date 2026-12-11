import { readFileSync } from "node:fs";
import { join } from "node:path";
import puppeteer from "puppeteer-core";

const root = process.argv[2];
const html = readFileSync(join(root, "scripts", "header.html"), "utf8");
const browser = await puppeteer.launch({ executablePath: process.env.CHROME_PATH, headless: true });
for (const mode of ["light", "dark"]) {
  const page = await browser.newPage();
  await page.setViewport({ width: 1200, height: 400, deviceScaleFactor: 2 });
  await page.setContent(html.replace("__MODE__", mode), { waitUntil: "networkidle0" });
  await page.evaluate(() => document.fonts.ready);
  const body = await page.$("body");
  await body.screenshot({ path: join(root, "assets", `header-${mode}.png`) });
}
await browser.close();
