import { test, expect } from "@playwright/test";

test("Public sample works without API access", async ({ page }) => {
  const requests: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/v1/")) requests.push(r.url());
  });
  await page.goto("/");
  const slider = page.getByRole("slider");
  await expect(slider).toHaveValue("4");
  await page.getByRole("button", { name: "26 tuần" }).click();
  await slider.press("ArrowRight");
  await expect(slider).toHaveValue("5");
  await page.getByRole("button", { name: "Bật nền tối" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  expect(requests).toEqual([]);
});

test("Live forecasts and table match the four demo cases", async ({ page }) => {
  await page.goto("/#/forecast");
  for (const [id, need] of Object.entries({
    SME0009: "5,306 tỷ",
    SME0007: "3,349 tỷ",
    SME1091: "4,035 tỷ",
    SME1338: "368 triệu",
  })) {
    await page.getByRole("button", { name: id }).click();
    await expect(page.locator(".metric strong").last()).toHaveText(need);
  }
  await page.locator(".chart summary").click();
  await expect(page.locator("tbody tr")).toHaveCount(26);
  await page.getByRole("button", { name: "13 tuần" }).click();
  await expect(page.locator("tbody tr")).toHaveCount(13);
  for (const width of [360, 390, 800, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
  }
});

test("A failed switch to SME clears the RM view, retry remains scoped", async ({
  page,
}) => {
  await page.goto("/#/forecast");
  await expect(page.locator(".chart")).toBeVisible();
  await page.route("**/analyze?role=sme", (r) => r.abort());
  await page.getByRole("combobox").selectOption("sme");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.locator(".chart")).toHaveCount(0);
  await expect(page.getByText("Góc nhìn nội bộ")).toHaveCount(0);
  await page.unroute("**/analyze?role=sme");
  await page.getByText("Thử lại").click();
  await expect(page.locator(".chart")).toBeVisible();
  await expect(page.locator(".tabs button")).toHaveCount(1);
  await expect(page.locator(".tabs button")).toHaveText("SME1091");
});
