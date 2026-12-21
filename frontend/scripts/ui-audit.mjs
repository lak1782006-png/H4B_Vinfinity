import { chromium } from 'playwright';
import { AxeBuilder } from '@axe-core/playwright';
import {writeFile} from 'node:fs/promises';
const browser=await chromium.launch({executablePath:process.env.CC_CHROMIUM_PATH||undefined});
const results=[];
try {
 for(const route of ['#/','#/demo','#/demo/cases','#/demo/SME1091/step/4','#/rm','#/advice/SME1091','#/review/SME1091']){
  const context=await browser.newContext({offline:true});
  const page=await context.newPage();
  await page.goto(new URL('../dist/CashCompass_Demo.html'+route,import.meta.url).href);
  await page.waitForSelector('main');
  await page.evaluate(()=>document.fonts.ready);
  await page.evaluate(()=>Promise.all(document.getAnimations().filter(a=>a.effect?.getTiming().iterations===1).map(a=>a.finished.catch(()=>{}))));
  const {violations}=await new AxeBuilder({page}).analyze();
  results.push({route,violations:violations.map(({id,impact,nodes})=>({id,impact,targets:nodes.map(n=>n.target)}))});
  console.log(route,violations.length);
  await context.close();
 }
 await writeFile('reports/axe.json',JSON.stringify(results,null,2));
} finally {await browser.close()}
