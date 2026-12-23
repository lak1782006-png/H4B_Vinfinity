import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const FRONTEND_DIR = path.resolve(__dirname, "..");
const TARGET_DEMO = path.join(FRONTEND_DIR, "demo", "CashCompass_Latest_Demo.html");
const DIST_HTML = path.join(FRONTEND_DIR, "dist", "index.html");

const srcArg = process.argv[2];
if (!srcArg) {
  console.error(
    "Usage: npm run ui:update -- <path/to/CashCompass_RXX_Demo.html>\n" +
      "Example: npm run ui:update -- \"C:\\Users\\you\\Downloads\\CashCompass_R88_Demo.html\"",
  );
  process.exit(1);
}

const srcPath = path.resolve(srcArg);
if (!fs.existsSync(srcPath)) {
  console.error(`[ui:update] File not found: ${srcPath}`);
  process.exit(1);
}

const rawHtml = fs.readFileSync(srcPath, "utf8");
if (!rawHtml.includes('<script type="module">')) {
  console.error('[ui:update] Invalid demo HTML: missing <script type="module"> block.');
  process.exit(1);
}

fs.mkdirSync(path.dirname(TARGET_DEMO), { recursive: true });
if (path.resolve(srcPath) !== path.resolve(TARGET_DEMO)) {
  fs.copyFileSync(srcPath, TARGET_DEMO);
  console.log(`[ui:update] Copied -> ${TARGET_DEMO}`);
} else {
  console.log(`[ui:update] Source is already ${TARGET_DEMO}, skipping copy.`);
}

console.log("[ui:update] Running npm run build (TypeScript + Vite + Live API injector)...");
const isWin = process.platform === "win32";
execFileSync(isWin ? "npm.cmd" : "npm", ["run", "build"], {
  cwd: FRONTEND_DIR,
  stdio: "inherit",
  shell: isWin,
});

if (!fs.existsSync(DIST_HTML)) {
  console.error(`[ui:update] Build failed: missing ${DIST_HTML}`);
  process.exit(1);
}

const distHtml = fs.readFileSync(DIST_HTML, "utf8");
const modStartTag = '<script type="module">';
const modStart = distHtml.indexOf(modStartTag);
const modEnd = distHtml.indexOf("</script>", modStart);
if (modStart === -1 || modEnd === -1) {
  console.error("[ui:update] Dist HTML missing <script type=\"module\"> block.");
  process.exit(1);
}

const tmpMod = path.join(os.tmpdir(), `cc_mod_check_${Date.now()}.mjs`);
try {
  fs.writeFileSync(tmpMod, distHtml.slice(modStart + modStartTag.length, modEnd), "utf8");
  execFileSync(process.execPath, ["--check", tmpMod], { stdio: "inherit" });
} finally {
  if (fs.existsSync(tmpMod)) fs.unlinkSync(tmpMod);
}

const bridgeMatch = distHtml.match(/<script id="cashcompass-live-bridge">([\s\S]*?)<\/script>/);
if (!bridgeMatch) {
  console.error("[ui:update] Dist HTML missing #cashcompass-live-bridge script.");
  process.exit(1);
}
new vm.Script(bridgeMatch[1]);

const sizeKb = (distHtml.length / 1024).toFixed(1);
console.log(`\n[ui:update] OK! Verified dist/index.html (${sizeKb} KB) — module & bridge syntax valid.`);
console.log(
  "\nNext steps:\n" +
    "  1. Test preview on your Vercel account: npm run deploy:preview\n" +
    "  2. Commit & open PR to main:\n" +
    "       git add frontend/demo/CashCompass_Latest_Demo.html\n" +
    '       git commit -m "feat(frontend): update demo UI"\n' +
    "       git push -u origin <your-branch>",
);
