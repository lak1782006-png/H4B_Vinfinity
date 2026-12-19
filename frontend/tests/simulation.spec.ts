import { test, expect, type Page } from "@playwright/test";
const live = (page: Page, id = "SME1091") =>
  page.goto("/#/forecast/" + id + "/sim");
const run = async (page: Page, value: string) => {
  const reply = page.waitForResponse(
    (r) =>
      r.url().includes("/what-if?role=rm") && r.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Tính kịch bản" }).click();
  const response = await reply;
  expect(response.status()).toBe(200);
  await expect(page.getByTestId("adjusted")).toHaveText(value);
  return response.request().postDataJSON();
};
test("Public simulator uses six offline snapshots without staff API", async ({
  page,
}) => {
  const calls: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/v1")) calls.push(r.url());
  });
  await page.goto("/#/try");
  for (const scope of ["Một hóa đơn", "Tất cả khoản thu"]) {
    await page.getByRole("button", { name: scope, exact: true }).click();
    for (let i = 0; i < 3; i++) {
      await page
        .getByRole("button", { name: i * 7 + " ngày", exact: true })
        .click();
      await expect(page.getByTestId("adjusted")).toHaveText(
        scope.startsWith("Một")
          ? "4,035 tỷ"
          : ["4,035 tỷ", "6,018 tỷ", "8,001 tỷ"][i],
      );
    }
  }
  await page.locator(".try .clear").click();
  await expect(page.getByTestId("adjusted")).toHaveText("4,035 tỷ");
  expect(calls).toEqual([]);
  await page.getByRole("button", { name: "14 ngày", exact: true }).click();
  await page.locator(".try .sim-actions a").click();
  await expect(page).toHaveURL(/#\/owner\/SME1091\?tab=try&delay=5$/);
  await expect(page.locator('.owner select[name="delay"]')).toHaveValue("5");
  await expect(page.locator(".owner")).toContainText("8,001 tỷ");
  await expect(page.locator(".live")).toHaveCount(0);
});
test("Invoice vs all receipts, weekly differences and history", async ({
  page,
}) => {
  await live(page);
  await page.locator(".live select").first().selectOption("AR-SME1091-0061");
  await page.locator("[name=weeks]").fill("2");
  expect((await run(page, "4,035 tỷ")).invoice_id).toBe("AR-SME1091-0061");
  await page.locator(".live select").first().selectOption("");
  expect((await run(page, "8,001 tỷ")).invoice_id).toBeNull();
  await expect(page.locator(".sim-metrics")).toContainText("+3,966 tỷ");
  await page.locator(".sim-result summary").click();
  await expect(page.locator("tbody tr")).toHaveCount(26);
  await page.locator(".saved>button").last().click();
  await expect(page.getByTestId("adjusted")).toHaveText("4,035 tỷ");
  await page.locator(".sim-actions .clear").click();
  await expect(page.getByTestId("adjusted")).toHaveCount(0);
  await page.locator(".workspace select").first().selectOption("sme");
  await expect(page.locator(".live")).toHaveCount(0);
  await expect(page.locator(".mode-switch")).toHaveCount(0);
});
test("Calendar extension requires a bill and uses exact supplier date", async ({
  page,
}) => {
  await live(page, "SME1338");
  await page.locator("[name=days]").fill("15");
  await expect(page.locator(".live select").last()).toHaveJSProperty(
    "required",
    true,
  );
  await page.locator(".live select").last().selectOption("AP-SME1338-0037");
  await expect(page.locator(".live")).toContainText("05/12/2026 → 20/12/2026");
  expect((await run(page, "352 triệu")).bill_id).toBe("AP-SME1338-0037");
  for (const width of [320, 360, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
  }
});
test("Revenue, equity and combined scenarios run independently", async ({
  page,
}) => {
  await live(page);
  await page.locator("[name=percent]").fill("-10");
  await run(page, "5,238 tỷ");
  await page.locator(".sim-actions .clear").click();
  await page.locator("[name=equity]").fill("100");
  expect((await run(page, "3,935 tỷ")).owner_equity_vnd).toBe(100000000);
  await page.locator("[name=equity]").fill("300");
  await page.locator("[name=percent]").fill("-5");
  await page.locator("[name=weeks]").fill("1");
  await run(page, "6,015 tỷ");
  await page.locator(".tabs button").filter({ hasText: "SME0009" }).click();
  await expect(page.locator(".saved")).toHaveCount(0);
  await expect(page.locator(".sim-empty")).toContainText("5.306.000.000");
});
test("Failed calculation never substitutes a snapshot", async ({ page }) => {
  await live(page);
  await page.route("**/what-if?role=rm", (r) => r.abort());
  await page.locator("[name=weeks]").fill("2");
  await page.locator("button[type=submit]").click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.getByTestId("adjusted")).toHaveCount(0);
  await page.unroute("**/what-if?role=rm");
  await run(page, "8,001 tỷ");
});
