import { chromium, expect } from "@playwright/test";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const browser = await chromium.launch({
  executablePath: process.env.CC_CHROMIUM_PATH,
});
try {
  const p = await browser.newPage({ offline: true, reducedMotion: "reduce" });
  p.setDefaultTimeout(5000);
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("request", (r) => {
    if (/^https?:/.test(r.url())) errors.push(r.url());
  });
  await p.goto(pathToFileURL(resolve("dist/CashCompass_Demo.html")).href);
  const dashboard = async () => {
    await p.evaluate(() => { location.hash = '#/rm'; });
    await expect(p.locator(".client")).toHaveCount(4);
  };
  await dashboard();
  for (let i = 0; i < 2; i++) {
    for (const width of [320, 390, 768, 1024, 1440]) {
      await p.setViewportSize({ width, height: 900 });
      expect(await p.evaluate(() => document.documentElement.scrollWidth)).toBe(
        width,
      );
    }
    await p.locator(".lang").click();
  }
  const filters = p.locator(".portfolio-tools button");
  for (const i of [1, 2, 3]) {
    await filters.nth(i).click();
    await expect(p.locator(".client")).toHaveCount(2);
  }
  const search = p.getByRole("searchbox");
  await search.fill("tra cham");
  await expect(p.locator(".client")).toHaveText(/SME1091/);
  await search.fill("xyz");
  await p.locator('.portfolio-rows [role="status"] button').click();
  await p.locator(".client").first().click();
  await expect(p.locator(".metric strong").last()).toHaveText("368 triệu");
  await p.locator(".mode-switch button").nth(1).click();
  await expect(p.locator(".options")).toContainText(
    "Không có thời gian dự phòng",
  );
  await p.locator(".mode-switch button").last().click();
  const run = async (value) => {
    await p.locator("button[type=submit]").click();
    await expect(p.getByTestId("adjusted")).toHaveText(value);
  };
  await p.locator("[name=days]").fill("15");
  await p.locator(".live select").last().selectOption("AP-SME1338-0037");
  await run("352 triệu");
  await p.locator(".tabs button").filter({ hasText: "SME1091" }).click();
  await p.locator(".mode-switch button").first().click();
  await expect(p.locator(".rail-id")).toContainText("SME1091");
  await p.locator(".plot input").hover();
  await expect(p.locator(".probe")).toContainText("So với dự phòng");
  await p.locator(".chart summary").click();
  for (const [i, week] of [3, 4, 11].entries()) {
    await p.locator(".jumps button").nth(i).click();
    await expect(p.locator(".plot input")).toHaveValue(String(week));
    await expect(p.locator("tr[aria-current=true] th")).toHaveText(
      String(week),
    );
  }
  await p.locator(".rail-links a").first().click();
  await p.locator(".advice .back").first().click();
  await expect(p.locator(".rail-id")).toContainText("SME1091");
  await p.locator(".mode-switch button").last().click();
  await p.locator(".live select").first().selectOption("AR-SME1091-0061");
  await p.locator("[name=weeks]").fill("2");
  await run("4,035 tỷ");
  await p.locator(".live select").first().selectOption("");
  await run("8,001 tỷ");
  await p.locator(".live select").first().selectOption("AR-SME1091-0060");
  await p.locator("button[type=submit]").click();
  await expect(p.locator(".sim-warning")).toContainText(
    "Chỉ dời 1.982.820.000",
  );
  await p.locator('.title a[href="#/advice/SME1091"]').click();
  await p.fill("#rm-note", "Bản ghi thử nghiệm");
  await dashboard();
  const file = p.locator('.to-file[href="#/advice/SME1091"]');
  await expect(file).toContainText("Bản nháp");
  await file.click();
  await expect(p.locator("#rm-note")).toHaveValue("Bản ghi thử nghiệm");
  for (const item of await p.locator(".task input").all()) await item.check();
  await p.locator(".review-toggle").click();
  const roles = p.locator(".roles button");
  await roles.last().click();
  await p.locator(".review .button").click();
  await roles.first().click();
  await p.locator(".review input").check();
  await p.locator(".review .button").click();
  await roles.nth(1).click();
  await p.locator(".review input").check();
  await p.locator(".decisions button").first().click();
  await p.getByRole("button", { name: /Phát hành/ }).click();
  await dashboard();
  await expect(file).toContainText("Đã phát hành");
  await file.click();
  await p.locator('a[href="#/owner/SME1091"]').first().click();
  await p.locator(".owner nav a").last().click();
  await expect(p.locator(".report-text")).toHaveText("Bản ghi thử nghiệm");
  p.once("dialog", d => d.accept());
  await p.getByRole("button", { name: "Rút đồng ý" }).click();
  await dashboard();
  await expect(file).toContainText("Rút quyền");
  await p.locator('#links a[href="#/demo"]').click();
  await expect(p.locator(".ct-choices a")).toHaveCount(4);
  for (const id of ["SME0009","SME1091","SME0007","SME1338"]) {
    const route = "#/demo/" + id + "/";
    await p.locator(".ct-choices a[href=\"" + route + "intro\"]").click();
    await p.getByText("Tự đi từng bước",{exact:true}).click();
    for (let step=1;step<=6;step++){
      await expect(p.locator(".ct-panel")).toContainText("Bước "+step+"/6");
      await expect(p.locator(".ct-device .owner")).toBeVisible();
      await p.locator(".ct-panel a.ct-fill").click();
    }
    await expect(p).toHaveURL(new RegExp(route+"result$"));
    await p.locator(".ct-back").first().click();
  }
  await p.evaluate(()=>{location.hash="#/owner/SME1338?tab=try"});
  await p.locator("select[name=extension]").selectOption("15");
  await expect(p.getByTestId("adjusted")).toHaveText("352 triệu");
  await p.reload();
  await expect(p.getByTestId("adjusted")).toHaveText("352 triệu");
  await p.getByText("Đặt lại",{exact:true}).click();
  await expect(p.getByTestId("adjusted")).toHaveText("368 triệu");
  expect(errors).toEqual([]);
  console.log("Offline demo passed without HTTP requests or page errors.");
} finally {
  await browser.close();
}
