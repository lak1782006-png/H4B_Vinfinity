import { test, expect, type Page } from "@playwright/test";
async function fits(page: Page) {
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
  }
}
test("Public chooser stays offline and guided cases use the matching analysis", async ({
  page,
}) => {
  const requests: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/v1/")) requests.push(r.url());
  });
  await page.goto("/");
  await page.locator('.actions a[href="#/demo"]').click();
  await expect(page.locator(".tiles a")).toHaveCount(4);
  await fits(page);
  expect(requests).toEqual([]);
  await page.locator(".tiles a").first().click();
  await expect(page.locator(".tour")).toContainText("MB · 10");
  for (const id of ["SME1091", "SME0007", "SME1338"]) {
    await page.locator(".tour-actions .button").click();
    await expect(page.locator(".workspace section h2").first()).toContainText(
      id,
    );
    if (id === "SME0007")
      await expect(page.locator(".tour")).toContainText("W26 · -3.076.525.000");
  }
  await page.locator(".mode-switch button").last().click();
  await page.locator(".presets button").click();
  await page.locator("button[type=submit]").click();
  await expect(page.getByTestId("adjusted")).toHaveText("352 triệu");
  await page.locator(".lang").click();
  await fits(page);
  await page.getByRole("button", { name: "Reset to baseline" }).click();
  await expect(page.locator(".metric strong").last()).toHaveText("368 m");
  await page.getByRole("button", { name: "Finish" }).click();
  await expect(page).toHaveURL(/#\/forecast\/SME1338$/);
});
test("Exit keeps live result and history without another analysis", async ({
  page,
}) => {
  await page.goto("/#/demo/SME1091");
  await page.locator(".mode-switch button").last().click();
  for (const [i, value] of ["4,035 tỷ", "8,001 tỷ"].entries()) {
    await page.locator(".presets button").nth(i).click();
    await page.locator("button[type=submit]").click();
    await expect(page.getByTestId("adjusted")).toHaveText(value);
  }
  await page.getByRole("button", { name: "Thoát hướng dẫn" }).click();
  await expect(page).toHaveURL(/#\/forecast\/SME1091\/sim$/);
  await expect(page.locator(".tour")).toHaveCount(0);
  await expect(page.getByTestId("adjusted")).toHaveText("8,001 tỷ");
  await expect(page.locator(".saved>button")).toHaveCount(2);
});
test("Switching role drops the RM guide", async ({ page }) => {
  await page.goto("/#/demo/SME0007");
  await expect(page.locator(".tour")).toContainText("W26");
  await page.locator(".title select").selectOption("sme");
  await expect(page.locator(".tour")).toHaveCount(0);
  await expect(page.locator(".mode-switch")).toHaveCount(0);
});
