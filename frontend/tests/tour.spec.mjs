import { expect } from "@playwright/test";
import { test, candidateUrl, openRoute, button } from "./browser.mjs";

for (const id of ["SME1091","SME0009","SME0007","SME1338"]) {
  test(id + " deep links, withdrawal, back and consent gate", async ({page}) => {
    const go = n => openRoute(page, candidateUrl, "/demo/"+id+"/step/"+n);
    const panel = page.locator(".ct-panel");
    const locked = async () => {
      await expect(panel).toContainText("Bước 4/6");
      await expect(panel).not.toContainText(/Bao thanh toán|97.923.370|R-19|Không nên vay/i);
      await expect(button(panel,"Tiếp")).toBeDisabled();
    };
    await go(2);
    await expect(page.locator("main")).not.toContainText(/97.923.370|Bao thanh toán|54 ngày|P-VPB-REV/i);
    await go(5);
    await locked();
    await page.locator(".owner-doc button").first().click();
    await go(6);
    await locked();
    await button(page,"Đồng ý sử dụng dữ liệu").click();
    await button(panel,"Phát").click();
    await expect(panel).toContainText("Bước 5/6");
    await button(panel,"Tiếp").click();
    await expect(panel).toContainText("Bước 6/6");
    if(id === "SME1091"){
      await button(page,"Gửi nhu cầu vay").click();
      await button(page,"Hủy").click();
      await button(page,"Gửi nhu cầu vay").click();
      await button(page,"Xác nhận gửi").click();
      await expect(panel).toContainText("Bạn đã gửi nhu cầu mô phỏng");
      await expect(panel).toContainText("97.923.370");
    } else await expect(button(page,"Gửi nhu cầu vay")).toHaveCount(0);
    await button(page,"Rút đồng ý").click();
    await button(page,"Xác nhận rút quyền").click();
    await locked();
    await page.goBack();
    await locked();
    await go(6);
    await locked();
  });
}
test("linked owner tabs retain the session",async({page})=>{
  await openRoute(page,candidateUrl,"/linked/owner/SME1091");
  for(const label of ["Kịch bản","Hồ sơ","Tư vấn","Dòng tiền"]){
    await page.getByRole("navigation",{name:"Không gian chủ doanh nghiệp"}).getByRole("link",{name:label,exact:true}).click();
    await expect(page).toHaveURL(/#\/linked\/owner\/SME1091\?tab=/);
  }
});
