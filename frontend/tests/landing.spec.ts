import { test, expect } from "@playwright/test";
test("Every public story opens the matching forecast", async ({ page }) => {
  await page.goto("/#stories");
  for (const id of ["SME0009", "SME1091", "SME0007", "SME1338"]) {
    await page.locator(".choices button").filter({ hasText: id }).click();
    await expect(page.locator(".board")).toContainText(id);
    await page.locator(".board a").click();
    await expect(page.locator(".workspace h2").first()).toContainText(id);
    await page.goBack();
    await expect(page.locator(".choices")).toBeVisible();
    await expect(page.locator(".board")).toContainText(id);
  }
});
test("Mobile navigation, disclosure and language persistence", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Switch to English" }).click();
  await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("link", { name: "How it works" }).click();
  await expect(page.locator("#process h2")).toBeInViewport();
  for (let i = 0; i < 4; i++) {
    await page.locator(".step").nth(i).click();
    await expect(page.locator(".proof small")).toContainText(
      "0" + (i + 1) + "/04",
    );
  }
  await page.locator(".comparison summary").last().click();
  await expect(page.locator(".pair").last()).toBeVisible();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await page.locator(".end a").click();
  await expect(page.locator(".metric strong").last()).toHaveText("4.035 bn");
  await expect(page.getByRole("slider")).toHaveAccessibleName("Choose week");
});
test("Full landing fits desktop and mobile in both languages", async ({
  page,
}) => {
  await page.goto("/");
  for (const lang of ["vi", "en"]) {
    if (lang === "en") await page.locator(".lang").click();
    for (const width of [320, 360, 390, 768, 820, 1001, 1024, 1440]) {
      await page.setViewportSize({ width, height: 850 });
      await page.evaluate(() => document.fonts.ready);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(width);
    }
  }
});
