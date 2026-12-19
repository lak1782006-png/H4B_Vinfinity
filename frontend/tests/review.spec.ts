import { test, expect, type Page } from "@playwright/test";
async function prepare(page: Page, id = "SME1091") {
  await page.goto("/#/advice/" + id);
  for (const item of await page.locator(".task input").all())
    await item.check();
  await page.fill("#rm-note", "Bản gốc");
  await page.locator(".review-toggle").click();
  await expect(page.locator(".review .button")).toBeDisabled();
  await page.locator(".roles button").last().click();
  await expect(page.locator(".review")).not.toContainText("Bản gốc");
  await page.locator(".review .button").click();
  await page.locator(".roles button").first().click();
}
async function submit(page: Page) {
  await page.locator(".review input").check();
  await page.locator(".review .button").click();
  await expect(page.locator(".decisions")).toHaveCount(0);
  await page.locator(".roles button").nth(1).click();
}
test("Return, revise and approve only the frozen text", async ({ page }) => {
  await prepare(page);
  await submit(page);
  await expect(page.locator(".decisions button").first()).toBeDisabled();
  await expect(page.locator(".decisions button").nth(1)).toBeDisabled();
  await page.fill("#reason", "Bổ sung căn cứ");
  await page.locator(".decisions button").nth(1).click();
  await page.locator(".roles button").first().click();
  await expect(page.locator(".review input")).toBeDisabled();
  await page.locator(".review .back").click();
  await page.fill("#rm-note", "Bản sửa đã thêm căn cứ");
  await page.locator(".review-toggle").click();
  await submit(page);
  await expect(page.locator(".ledger details")).toHaveCount(2);
  await page.locator(".ledger summary").first().click();
  await expect(page.locator(".ledger details").first()).toContainText(
    "Bản gốc",
  );
  await page.locator(".review input").check();
  await page.locator(".decisions button").first().click();
  await expect(page.locator(".review-bar")).toContainText("V2 · Đã duyệt");
  await page.locator(".review-toggle").click();
  await expect(page.locator("#rm-note")).toHaveCount(0);
  await expect(page.locator(".draft-note")).toHaveText(
    "Bản sửa đã thêm căn cứ",
  );
});
test("Withdrawal removes pending authority, regrant never restores it", async ({
  page,
}) => {
  await prepare(page, "SME0007");
  page.once("dialog", d => d.accept());
  await submit(page);
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 880 });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
  }
  await page.locator(".roles button").last().click();
  await page.locator(".review .button").click();
  await page.locator(".review .button").click();
  await page.locator(".roles button").nth(1).click();
  await expect(page.locator(".decisions")).toHaveCount(0);
  await expect(page.locator(".review")).not.toContainText("Bản gốc");
});
test("Unresolved repayment blocks both samples and rejection locks the case", async ({
  page,
}) => {
  for (const id of ["SME0009", "SME1338"]) {
    await prepare(page, id);
    await expect(page.locator(".review input")).toBeDisabled();
    await page.goto("/");
  }
  await prepare(page);
  await submit(page);
  await page.fill("#reason", "Cần chứng từ");
  await page.locator(".reject").click();
  await expect(page.locator(".review-bar")).toContainText("Đã từ chối");
  await page.locator(".roles button").first().click();
  await expect(page.locator(".review input")).toHaveCount(0);
});
