import {chromium} from "playwright";
import fs from "node:fs";
import {pathToFileURL} from "node:url";
import {resolve} from "node:path";
import assert from "node:assert/strict";
const browser=await chromium.launch({executablePath:process.env.CC_CHROMIUM_PATH||"C:/Program Files/Google/Chrome/Application/chrome.exe"});
const html=pathToFileURL(resolve("dist/CashCompass_Demo.html")).href;
const result={runs:[],layout:[],filters:[],errors:[]};
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const go=async(p,h)=>{await p.goto(html+h);await wait(180)};
const visit=async(p,id)=>{await go(p,"#/advice/"+id);await p.getByRole("button",{name:"Chuyển sang SME",exact:true}).click();await p.getByRole("button",{name:"Đồng ý sử dụng dữ liệu",exact:true}).click();await p.locator(".wf-rank").waitFor()};
try{
for(const run of [1,2]){
 const start=Date.now(),p=await browser.newPage({offline:true,viewport:{width:run===1?1440:1366,height:900},reducedMotion:"reduce"});p.setDefaultTimeout(3500);p.on("pageerror",e=>result.errors.push(e.message));p.on("request",r=>{if(r.url().startsWith("http"))result.errors.push("External "+r.url())});p.on("dialog",d=>d.accept());
 try{await go(p,"#/demo/cases");assert.equal(await p.locator(".rg-case-actions a").count(),4);
 for(const id of ["SME1091","SME0009","SME1338","SME0007"]){await go(p,"#/owner/"+id+"?tab=cash");assert((await p.locator("main").innerText()).includes("Dòng tiền"));await go(p,"#/owner/"+id+"?tab=try");await visit(p,id);assert(await p.locator(".wf-rank").isVisible());}
 await go(p,"#/advice/SME1091");await p.locator(".wf-review input[type=date]").fill("2027-02-11");await p.locator(".wf-review textarea").fill("Xác nhận bản mô phỏng");await p.getByRole("button",{name:"Gửi đánh giá lại"}).click();await p.locator(".wf-verify input").waitFor();for(const x of await p.locator(".task input").all())await x.check();await p.locator(".wf-verify input").check();await p.getByRole("button",{name:"Gửi Checker"}).click();await p.getByText("Chờ Checker",{exact:true}).waitFor();await p.locator(".wf-roles button").nth(1).click();await p.locator(".wf-verify input").check();await p.getByRole("button",{name:"Duyệt và phát hành"}).click();await p.getByText("Đã phát hành",{exact:true}).waitFor();await go(p,"#/owner/SME1091?tab=report");assert((await p.locator(".owner-report").innerText()).includes("AR-SME1091-0061"));await p.getByRole("button",{name:"Gửi nhu cầu vay"}).click();await p.getByText("Đã gửi nhu cầu. Chờ ngân hàng tiếp nhận.",{exact:true}).waitFor();await p.screenshot({path:"evidence/rehearsal-"+run+".png"});result.runs.push({run,seconds:(Date.now()-start)/1000,pass:true});
 }catch(e){result.runs.push({run,seconds:(Date.now()-start)/1000,pass:false,error:e.message});}
 if(run===1) {
 await go(p,"#/rm");for(const [label,n] of [["Trong 7 ngày",2],["Cần xác minh SF-03",3],["Thị trường",2],["Chỉ VPBank",2]]){await p.getByRole("button",{name:label,exact:true}).click();const actual=await p.locator(".client").count();result.filters.push({label,expected:n,actual});}
 for(const theme of ["light","dark"]){await p.evaluate(t=>{document.documentElement.dataset.theme=t;localStorage.setItem("cc.theme",t)},theme);
 for(const w of [320,375,390,768,1024,1366,1440]){await p.setViewportSize({width:w,height:900});for(const h of ["#/owner/SME1091","#/owner/SME1091?tab=try","#/advice/SME1091","#/forecast/SME1091/compare","#/forecast/SME1091/sim","#/demo/cases"]){await go(p,h);const width=await p.evaluate(()=>document.documentElement.scrollWidth);result.layout.push({theme,w,h,width,pass:width<=w+1});if(width>w+1)console.log("overflow",theme,w,h,width);if(theme==="light"&&w===390&&h==="#/owner/SME1091")await p.screenshot({path:"evidence/mobile-cash.png"});}}
 }
 }
 await p.close();
}
}finally{await browser.close();fs.writeFileSync("evidence/rehearsal.json",JSON.stringify(result,null,2));console.log(JSON.stringify({runs:result.runs,filters:result.filters,layout:result.layout.length,overflow:result.layout.filter(x=>!x.pass),errors:result.errors},null,2))}
