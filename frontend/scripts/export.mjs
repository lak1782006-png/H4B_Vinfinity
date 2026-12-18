// Package only the four synthetic case snapshots. Never read a live API at export.
import { readFileSync, writeFileSync, readdirSync } from "node:fs";
const path = "dist/assets/";
const assets = readdirSync(path);
function read(suffix) {
  const matches = assets.filter((x) => x.endsWith(suffix));
  if (matches.length !== 1)
    throw Error("Expected a single " + suffix + " bundle");
  return readFileSync(path + matches[0], "utf8");
}
let css = read(".css");
for (const name of assets.filter((x) => x.endsWith(".woff2"))) {
  css = css.replaceAll(
    "/assets/" + name,
    "data:font/woff2;base64," + readFileSync(path + name).toString("base64"),
  );
}
const cases = JSON.stringify(
  JSON.parse(readFileSync("scripts/cases.json", "utf8")),
).replaceAll("<", "\\u003c");
const js = read(".js").replaceAll("</script", "<\\/script");
writeFileSync(
  "dist/CashCompass_Demo.html",
  `<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CashCompass</title><style>${css}</style></head><body><div id="root"></div><script>window.cashCompassSamples=${cases}</script><script type="module">${js}</script></body></html>`,
);
