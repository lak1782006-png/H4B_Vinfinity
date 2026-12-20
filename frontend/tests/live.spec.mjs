import {test,expect} from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
test.use({offline:false});
test("isolated live build, API failures and strict schema",async({page:p})=>{
 const assets=path.resolve("dist-live");const js=fs.readdirSync(path.join(assets,"assets")).find(n=>n.endsWith(".js"));const text=fs.readFileSync(path.join(assets,"assets",js),"utf8");expect(text).not.toContain("AR-SME1091-0061");expect(text).not.toContain("P-VPB-FACT");expect(text).not.toContain("cashCompassSamples");
 let mode="403";const calls=[];
 await p.route("http://sandbox.test/**",async r=>{const u=new URL(r.request().url());if(u.pathname.startsWith("/api/")){calls.push(u.pathname);if(u.pathname==="/api/session")return r.fulfill({json:{token:"sandbox-token",user:{id:"rm.linh",role:"rm"}}});if(u.pathname==="/api/portfolio")return r.fulfill({json:{rows:[{sme_id:"SME1234"}]}});if(u.pathname.endsWith("/consent")){if(mode==="403")return r.fulfill({status:403,json:{}});return r.fulfill({json:{sme_id:"SME1234",cic:true,customer_data:true}})}if(mode==="404")return r.fulfill({status:404,json:{}});if(mode==="bad")return r.fulfill({contentType:"text/html",body:"invalid"});if(mode==="empty")return r.fulfill({json:{}});if(mode==="identity")return r.fulfill({json:{sme_id:"OTHER",forecast:{},advice_visible:false}});return r.fulfill({status:500,json:{}})}
 const f=path.join(assets,u.pathname==="/"?"/index.html":u.pathname);if(!fs.existsSync(f))return r.fulfill({status:404});await r.fulfill({path:f,contentType:f.endsWith(".js")?"application/javascript":f.endsWith(".css")?"text/css":f.endsWith(".html")?"text/html":"font/woff2"})});
 await p.goto("http://sandbox.test/");await p.getByRole("button",{name:"Đăng nhập"}).click();await expect(p.getByRole("button",{name:"SME1234"})).toBeVisible();
 for(const m of ["403","404","bad","empty","identity","500"]){mode=m;await p.getByRole("button",{name:"SME1234"}).click();await expect(p.getByRole("alert")).toBeVisible();await expect(p.locator("main")).not.toContainText("4.035.000.000");await expect(p.getByText("Dự báo 26 tuần")).toHaveCount(0);}
 expect(calls.some(c=>c.includes("/api/v1/"))).toBe(false);await p.screenshot({path:"evidence/live-failure.png"});
});
