import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";
import { join } from "node:path";

const systemChrome = process.env.ProgramFiles &&
  join(process.env.ProgramFiles, "Google", "Chrome", "Application", "chrome.exe");
const executablePath = process.env.CC_CHROMIUM_PATH ||
  (systemChrome && existsSync(systemChrome) ? systemChrome : undefined);

export default defineConfig({
  testDir: "./tests",
  forbidOnly: Boolean(process.env.CI),
  workers: 2,
  timeout: 35_000,
  expect: { timeout: 5_000 },
  use: {
    browserName: "chromium",
    launchOptions: { executablePath },
    offline: true,
    reducedMotion: "reduce",
    viewport: { width: 1440, height: 900 },
    trace: "off",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "baseline", testMatch: "**/*.baseline.mjs" },
    { name: "candidate", testMatch: "**/*.spec.mjs" },
  ],
});
