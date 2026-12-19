import { test, expect } from "@playwright/test";

test("Public stories open the matching guided intro and preserve the way back", async ({ page }) => {
  await page.goto("/#stories");
  await expect(page.locator('a[href^="#/rm"],a[href^="#/forecast"],a[href^="#/advice"]')).toHaveCount(0);
  await expect(page.locator("#stories a")).toHaveCount(4);
  for (const id of ["SME0009", "SME1091", "SME0007", "SME1338"]) {
    const href = "#/demo/" + id + "/intro";
    await page.locator('#stories a[href="' + href + '"]').click();
    await expect(page.locator(".ct-intro h1")).toBeVisible();
    await expect(page.locator('a[href="#/demo/' + id + '/step/1"]').first()).toBeVisible();
    await page.goBack();
    await expect(page.locator("#stories")).toBeInViewport();
  }
});

test("Mobile language, theme and public links", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Switch to English" }).click();
  await page.getByRole("button", { name: "Dark theme" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.locator(".cpCopy h1")).toContainText("See cash gaps early");
  await page.locator(".cpLinks .cpPrimary").click();
  await expect(page).toHaveURL(/#\/demo$/);
  await page.goBack();
  await page.getByRole("link", { name: "Try it yourself" }).click();
  await expect(page).toHaveURL(/#\/try$/);
  await expect(page.locator("#try")).toBeVisible();
});

test("Landing fits desktop and mobile in both languages", async ({ page }) => {
  await page.goto("/");
  for (const lang of ["vi", "en"]) {
    if (lang === "en") await page.getByRole("button", { name: "Switch to English" }).click();
    for (const width of [320, 360, 390, 768, 820, 1001, 1024, 1440]) {
      await page.setViewportSize({ width, height: 850 });
      await page.evaluate(() => document.fonts.ready);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    }
  }
});

test("Sample chart offers keyboard access without a staff API call", async ({ page }) => {
  const requests: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/v1")) requests.push(r.url());
  });
  await page.goto("/");
  const slider = page.getByRole("slider", { name: "Số dư cuối tuần" });
  await expect(slider).toHaveValue("4");
  await expect(page.locator(".cpReadout")).toContainText("-3.157.704.000");
  await slider.press("Home");
  await expect(slider).toHaveValue("1");
  await expect(page.locator(".cpReadout")).toContainText("2.192.146.000");
  await slider.press("End");
  await expect(slider).toHaveValue("26");
  await expect(page.locator(".cpReadout")).toContainText("2.457.649.000");
  await expect(page.locator(".cpGraph a")).toHaveAttribute("href", "#/demo/SME1091/intro");
  expect(requests).toEqual([]);
});
