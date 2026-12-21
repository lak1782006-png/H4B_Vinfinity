import { test, expect } from "@playwright/test";
test("Offline draft edits are scoped, preview is read-only and reset is local", async ({
  page,
}) => {
  const calls: string[] = [];
  page.on("request", (r) => {
    if (["xhr", "fetch"].includes(r.resourceType())) calls.push(r.url());
  });
  await page.goto("/#/demo/SME1091/result");
  await page.getByRole("link", { name: "Mở hồ sơ chuyên viên mô phỏng" }).click();
  const note = page.locator("textarea");
  await note.fill("Kiểm tra lịch thu");
  await page.getByRole("checkbox").nth(1).check();
  await expect(page.locator("progress")).toHaveJSProperty("value", 2);
  await page.getByRole("button", { name: "Xem trước" }).click();
  await expect(page.locator(".draft-note")).toHaveText("Kiểm tra lịch thu");
  await expect(page.getByRole("checkbox").first()).toBeDisabled();
  await page.getByRole("link", { name: "SME0007" }).click();
  await expect(page.locator(".option-stats strong").nth(1)).toHaveText("0 ₫");
  await expect(note).toHaveValue("");
  await note.fill("Rà soát chi phí");
  await page.getByRole("link", { name: "SME1091" }).click();
  await expect(note).toHaveValue("Kiểm tra lịch thu");
  page.once("dialog", d => d.accept());
  await page.getByRole("button", { name: "Đặt lại hồ sơ" }).click();
  await expect(note).toHaveValue("");
  await expect(page.locator("progress")).toHaveJSProperty("value", 1);
  await page.getByRole("link", { name: "SME0007" }).click();
  await expect(note).toHaveValue("Rà soát chi phí");
  await page.reload();
  await expect(note).toHaveValue("");
  expect(calls).toEqual([]);
});
test("Illustrative case details, mobile and desktop", async ({ page }) => {
  await page.goto("/#/advice/SME0009");
  await expect(page.locator("article")).toContainText("262,160");
  await page.getByRole("link", { name: "SME1338" }).click();
  await expect(page.locator(".risk")).toContainText("320,745");
  await expect(page.locator(".task input:not(:checked)")).toHaveCount(2);
  for (const lang of ["vi", "en"]) {
    if (lang === "en") await page.locator(".lang").click();
    for (const width of [320, 390, 768, 900, 1440]) {
      await page.setViewportSize({ width, height: 850 });
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(width);
    }
  }
});
