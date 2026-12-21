import { test, expect } from "@playwright/test";
test("Compare live plans, scope, funding need and supplier deadline", async ({
  page,
}) => {
  await page.goto("/#/forecast/SME0009/compare");
  const panel = page.locator(".options");
  await expect(panel).toContainText("229.195.941");
  await expect(panel.locator("tbody")).toContainText("P-VPB-REV");
  await expect(panel).toContainText("xác minh nguồn trả");
  await page.getByRole("button", { name: "SME1091" }).click();
  await expect(panel).toContainText("82,785,000");
  await expect(panel).toContainText("97.923.370");
  await panel.locator("details").last().locator("summary").click();
  await expect(panel).not.toContainText(/P-MB-|P-VCB-|Vietcombank/);
  await page.getByRole("button", { name: "SME0007" }).click();
  await expect(panel).toContainText("-3.249.727.940");
  await expect(panel.locator(".option-stats strong").nth(1)).toHaveText("0 ₫");
  await expect(panel.locator(".chosen")).toHaveCount(0);
  await page.getByRole("button", { name: "SME1338" }).click();
  await expect(panel).toContainText("Không có thời gian dự phòng");
  await expect(panel.locator("li").filter({ hasText: "Thiếu ·" })).toHaveCount(
    2,
  );
  await expect(
    panel.locator("li").filter({ hasText: "RM cần soạn" }),
  ).toHaveCount(1);
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 840 });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
  }
  await page.locator(".title select").selectOption("sme");
  await expect(panel).toHaveCount(0);
  await expect(page.locator(".mode-switch")).toHaveCount(0);
});
test("Unknown scope and stale analyses block comparisons", async ({ page }) => {
  for (const field of ["scope", "stale"]) {
    await page.route("**/analyze?role=rm", async (route) => {
      const response = await route.fetch();
      const json = await response.json();
      if (field === "scope") json.case_summary.pham_vi_tu_van = "unknown";
      else json.governance.fingerprint_matches = false;
      await route.fulfill({ response, json });
    });
    await page.goto("/#/forecast/SME1091/compare");
    await expect(page.getByText(/Chưa thể xác minh/)).toBeVisible();
    await expect(page.locator(".options")).toHaveCount(0);
    await page.goto("/");
    await page.unroute("**/analyze?role=rm");
  }
});
