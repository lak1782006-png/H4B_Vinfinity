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
test("Hero, story and forecast links share the selected sample offline", async ({
  page,
}) => {
  const requests: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/v1")) requests.push(r.url());
  });
  await page.goto("/");
  for (const [id, week] of [
    ["SME0007", "26"],
    ["SME1338", "1"],
    ["SME0009", "4"],
    ["SME1091", "4"],
  ]) {
    await page.locator(".story-switch button").filter({ hasText: id }).click();
    await expect(page.locator(".preview input")).toHaveValue(week);
    for (const link of [".hero .primary", ".source a", ".board a", ".end a"])
      await expect(page.locator(link)).toHaveAttribute(
        "href",
        "#/forecast/" + id,
      );
  }
  await page.locator(".choices button").last().click();
  await expect(page.locator(".hero .source")).toContainText("SME1338");
  await page.reload();
  await expect(page.locator(".story-switch [aria-pressed=true]")).toContainText(
    "SME1338",
  );
  expect(requests).toEqual([]);
});
