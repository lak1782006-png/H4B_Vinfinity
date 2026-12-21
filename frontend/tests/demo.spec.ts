import { test, expect, type Page } from "@playwright/test";

async function fits(page: Page) {
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
  }
}

test("Public picker and all four stories stay offline and separate from staff tools", async ({ page }) => {
  const requests: string[] = [];
  page.on("request", r => {
    if (r.url().includes("/api/v1/")) requests.push(r.url());
  });
  await page.goto("/#/demo");
  await expect(page.locator(".ct-choices a")).toHaveCount(4);
  await fits(page);
  for (const id of ["SME0009", "SME1091", "SME0007", "SME1338"]) {
    await page.locator('.ct-choices [href="#/demo/' + id + '/intro"]').click();
    await page.getByText("Tự đi từng bước", { exact: true }).click();
    const panel = page.locator(".ct-panel");
    for (let step = 1; step <= 6; step++) {
      await expect(panel).toContainText("Bước " + step + "/6");
      await expect(page).toHaveURL(new RegExp("#/demo/" + id + "/step/" + step + "$"));
      await expect(page.locator(".ct-device .cc-embedded")).toHaveCount(1);
      await expect(page.locator('.ct-device a[href^="#/advice"], .ct-device a[href="#/rm"]')).toHaveCount(0);
      if (step === 6) await expect(page.locator(".ct-device")).toContainText("Chưa có tư vấn");
      await panel.locator(".ct-fill").click();
    }
    await expect(page).toHaveURL(new RegExp("#/demo/" + id + "/result$"));
    await expect(page.locator('.ct-intro a[href="#/advice/' + id + '"]')).toHaveCount(1);
    await page.locator('.ct-intro a[href="#/demo"]').click();
  }
  expect(requests).toEqual([]);
});

test("Single and portfolio delays sync across the phone and story", async ({ page }) => {
  await page.goto("/#/demo/SME1091/step/3");
  const options = page.locator(".ct-shock button");
  const phone = page.locator(".ct-device");
  await expect(options.first()).toHaveAttribute("aria-pressed", "true");
  await expect(phone).toContainText("4,035 tỷ");
  await options.last().click();
  await expect(phone).toContainText("8,001 tỷ");
  await phone.locator("select").selectOption("0");
  await expect(page.locator('.ct-shock [aria-pressed="true"]')).toHaveCount(0);
  await phone.locator("select").selectOption("2");
  await expect(options.first()).toHaveAttribute("aria-pressed", "true");
  await fits(page);
  await page.locator('.ct-panel a[href="#overview"]').click();
  await expect(page).toHaveURL(/#overview$/);
});

test("Playback advances, pauses, resumes and finishes without changing consent", async ({ page }) => {
  await page.clock.install();
  await page.goto("/#/demo/SME1091/intro");
  await page.getByText("Xem tự động", { exact: true }).click();
  const panel = page.locator(".ct-panel");
  await expect(panel).toContainText("Bước 1/6");
  await panel.getByRole("button", { name: "Tạm dừng" }).click();
  await page.clock.fastForward(13000);
  await expect(panel).toContainText("Bước 1/6");
  await panel.getByRole("button", { name: "Phát" }).click();
  for (let step = 2; step <= 6; step++) {
    await page.clock.fastForward(12100);
    await expect(panel).toContainText("Bước " + step + "/6");
  }
  await expect(page.locator(".ct-device")).toContainText("Chưa có tư vấn");
  await page.clock.fastForward(12100);
  await expect(page).toHaveURL(/SME1091\/result$/);
});
