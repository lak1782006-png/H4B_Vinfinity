import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {createHash} from "node:crypto";
const data=JSON.parse(fs.readFileSync("scripts/cases.json"));
const rows=JSON.parse(fs.readFileSync("evidence/weekly-baseline.json"));
test("104 independent audit rows against unchanged fixture",()=>{assert.equal(rows.length,104);for(const r of rows){const p=data[r[0]].cashflow_26w[r[1]-1];assert.equal(p.tuan,r[1]);assert.equal(p.thu_ky_vong_vnd,r[5]);assert.equal(p.chi_ky_vong_vnd,r[6]);assert.equal(p.so_du_cuoi_vnd,r[7]);} });
test("fixture exact hash and baseline HTML unchanged",()=>{const hash=p=>createHash("sha256").update(fs.readFileSync(p)).digest("hex");const m=JSON.parse(fs.readFileSync("evidence/baseline-manifest.json"));assert.equal(hash("scripts/cases.json"),m.integrated["scripts/cases.json"]);if(fs.existsSync("../compare-547beabe/CashCompass_V3_RM_New_547beabe.html")){assert.equal(hash("../compare-547beabe/CashCompass_V3_RM_New_547beabe.html"),"d183dc08f55f00491e723b0cc0828112494e96c6d3e6ecf7cbdad61c7e9db490");for(const [kind,files] of Object.entries(m)){if(!["original","integrated"].includes(kind))continue;for(const [path,digest] of Object.entries(files))assert.equal(hash("../compare-547beabe/"+kind+"/"+path),digest);}}});
