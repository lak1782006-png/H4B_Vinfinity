import { expect, test as base } from "@playwright/test";
import { fileURLToPath } from "node:url";

export const baselineUrl = new URL(
  "../../compare-547beabe/CashCompass_V3_RM_New_547beabe.html", import.meta.url,
);
export const candidateUrl = process.env.CC_DEMO_HTML
  ? new URL(`file://${fileURLToPath(new URL("../dist/", import.meta.url))}`)
  : new URL("../dist/CashCompass_Demo.html", import.meta.url);

export const test = base.extend({
  page: async ({ page }, use) => {
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("request", (request) => {
      if (/^https?:/.test(request.url())) errors.push(`HTTP request: ${request.url()}`);
    });
    await use(page);
    expect(errors, "Offline HTML must run without HTTP or page errors").toEqual([]);
  },
});

export const button = (scope, name) => scope.getByRole("button", { name, exact: typeof name === "string" });
export const link = (scope, name) => scope.getByRole("link", { name, exact: typeof name === "string" });

export async function openRoute(page, url, route) {
  const target = new URL(url);
  target.hash = route;
  await page.goto(target.href);
}

export async function grantConsent(page, url, caseId = "SME1091") {
  await openRoute(page, url, `/advice/${caseId}`);
  await button(page, "SME").click();
  await button(page, "Đồng ý sử dụng dữ liệu").click();
  await expect(button(page, "Gửi Checker")).toBeVisible();
}

export async function choosePartial(page) {
  await page.getByRole("radio", { name: /Giải ngân hạn mức VPBank đang có/ }).check();
  const update = button(page, "Cập nhật phương án");
  await expect(update).toBeDisabled();
  await page.getByRole("textbox", { name: "Lý do đổi gói" }).fill("Không chuyển nhượng khoản phải thu");
  await update.click();
  await expect(page.getByRole("main")).toContainText(/3[,.]33\s*%/);
}

export async function checkDocuments(page) {
  for (const name of [/Hóa đơn bán hàng/, /Giấy đăng ký doanh nghiệp/, /Tờ khai thuế/, /Xác nhận công nợ/]) {
    await page.getByRole("checkbox", { name }).check();
  }
}

export async function submitAndRelease(page) {
  await page.getByRole("checkbox", { name: /Tôi đã đối chiếu dữ liệu/ }).check();
  await button(page, "Gửi Checker").click();
  await button(page, "Checker").click();
  await page.getByRole("checkbox", { name: /Đã kiểm tra độc lập phiên bản/ }).check();
  await button(page, "Duyệt và phát hành").click();
  await link(page, /Cổng chủ doanh nghiệp/).click();
  await expect(page).toHaveURL(/#\/owner\/SME\d+\?tab=report/);
}
