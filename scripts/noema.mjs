import { readFileSync, writeFileSync } from "node:fs";

const SITE = "https://noema-learn.uk";
const AUTHOR = "Yudai Taguchi";
const SHOW = 6;
const README = new URL("../README.md", import.meta.url);

const xml = await (await fetch(`${SITE}/sitemap.xml`)).text();
const urls = [...xml.matchAll(/<loc>([^<]+\/articles\/[^<]+)<\/loc>/g)].map((m) => m[1]);

const articles = [];
for (const url of urls) {
  const html = await (await fetch(url)).text();
  for (const m of html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)) {
    let data;
    try { data = JSON.parse(m[1]); } catch { continue; }
    for (const d of [data].flat()) {
      if (!["Article", "BlogPosting", "TechArticle"].includes(d["@type"])) continue;
      if (![d.author].flat().some((a) => a?.name === AUTHOR)) continue;
      articles.push({ title: d.headline, url, date: (d.datePublished || "").slice(0, 10) });
    }
  }
}
articles.sort((a, b) => b.date.localeCompare(a.date) || a.title.localeCompare(b.title));

if (articles.length === 0) {
  console.error("no articles found; README left unchanged");
  process.exit(0);
}

const lines = [
  `これまでに ${articles.length} 本書きました。新しい順に ${SHOW} 本を載せています（毎週自動で更新）。`,
  "",
  ...articles.slice(0, SHOW).map((a) => `- ${a.date.replaceAll("-", ".")}　[${a.title}](${a.url})`),
];

const readme = readFileSync(README, "utf8");
const next = readme.replace(
  /<!-- noema:start -->[\s\S]*<!-- noema:end -->/,
  `<!-- noema:start -->\n${lines.join("\n")}\n<!-- noema:end -->`,
);
if (next !== readme) writeFileSync(README, next);
console.log(`${articles.length} articles`);
