import { test, expect } from "@playwright/test";
test("Owner has cash, offline what-if and mock files without staff data", async ({
  page,
}) => {
  const calls: string[] = [];
  page.on("request", (r) => {
    if (["xhr", "fetch"].includes(r.resourceType())) calls.push(r.url());
  });
  await page.goto("/#/owner/SME1091");
  await expect(page.locator(".cc-summary")).toContainText("4,035 tỷ");
  await expect(page.locator('.owner a[href^="#/advice"], .owner a[href^="#/rm"]')).toHaveCount(0);
  await expect(page.locator(".tabs,.ledger,.draft-note")).toHaveCount(0);
  await page.locator(".owner article summary").click();
  await expect(page.locator("tbody tr")).toHaveCount(26);
  const tabs = page.locator(".owner nav a");
  await expect(tabs).toHaveCount(4);
  await tabs.nth(1).click();
  await page.locator("select").selectOption("2");
  await expect(page.getByTestId("adjusted")).toHaveText("4,035 tỷ");
  await expect(page.locator(".cc-impact")).toContainText("tuần 11");
  await page.locator("select").selectOption("5");
  await expect(page.getByTestId("adjusted")).toHaveText("8,001 tỷ");
  await page.reload();
  await expect(page.getByTestId("adjusted")).toHaveText("8,001 tỷ");
  await page.locator("input[type=range]").press("ArrowRight");
  await expect(page.getByTestId("adjusted")).toHaveText("7,991 tỷ");
  await page.getByRole("button", { name: "Đặt lại" }).click();
  await expect(page.getByTestId("adjusted")).toHaveText("4,035 tỷ");
  await tabs.nth(2).click();
  await expect(page.locator(".owner-doc button").first()).toBeDisabled();
  await page.locator(".owner .button").click();
  await page.locator(".owner-doc button").first().click();
  await expect(page.locator(".owner-doc button").first()).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  for (const width of [320, 390, 768, 900, 1440]) {
    await page.setViewportSize({ width, height: 870 });
    for (const tab of await tabs.all()) {
      await tab.click();
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(width);
    }
  }
  await page.evaluate(() => { location.hash = "#/advice/SME1091"; });
  await expect(page.locator(".evidence")).toContainText("Chờ đối chiếu");
  await expect(page.locator(".task input").nth(1)).not.toBeChecked();
  await page.locator('a[href="#/owner/SME1091"]').click();
  await tabs.nth(2).click();
  await expect(page.locator(".owner-doc button").first()).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  expect(calls).toEqual([]);
});
test("Approval alone is insufficient. Release shows exact text and withdrawal locks it", async ({
  page,
}) => {
  await page.goto("/#/advice/SME1091");
  for (const item of await page.locator(".task input").all())
    await item.check();
  await page.fill("#rm-note", "Nội dung riêng V1");
  await page.locator(".review-toggle").click();
  await page.locator(".roles button").last().click();
  await page.locator(".review .button").click();
  await page.locator(".roles button").first().click();
  await page.locator(".review input").check();
  await page.locator(".review .button").click();
  await page.locator(".roles button").nth(1).click();
  await page.fill("#reason", "Ghi chú nội bộ");
  await page.locator(".review input").check();
  await page.locator(".decisions button").first().click();
  const enter = async () => {
    await page.locator(".review aside a").click();
    await page.locator(".owner nav a").last().click();
  };
  await enter();
  await expect(page.locator(".owner")).not.toContainText("Nội dung riêng");
  await page.evaluate(() => { location.hash = "#/review/SME1091"; });
  await page.locator(".roles button").nth(1).click();
  await page.getByRole("button", { name: /Phát hành/ }).click();
  await enter();
  await expect(page.locator(".report-text")).toHaveText("Nội dung riêng V1");
  await expect(page.locator(".owner")).not.toContainText("Ghi chú nội bộ");
  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Rút đồng ý" }).click();
  await expect(page.locator(".report-text,.owner-report .button")).toHaveCount(
    0,
  );
  await page.locator(".owner nav a").nth(2).click();
  await page.locator(".owner .button").click();
  await page.locator(".owner nav a").last().click();
  await expect(page.locator(".report-text")).toHaveCount(0);
});
