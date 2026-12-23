import raw from "../../scripts/cases.json";
import { samples } from "../features/advice/samples";
import { mayRelease, mayRequest, v3Ranking, type Snapshot, type Actor, type Action, type WorkflowPort } from "./contract";
import { samplePort } from "./demo";
import {checkSlaLock} from "../features/demo/mockAdapter";
import type { AnalyzeResponse } from "../api/cashcompassApi";

export const maker:Actor={role:"rm",id:"RM-01"};
export const checker:Actor={role:"credit_checker",id:"Checker-02"};
const owner:Actor={role:"sme",id:"SME"};
type Entry={text:string;note:string;comment:string;version:number;status:Snapshot["status"]};
const stamp=()=>new Date().toLocaleString("vi-VN",{timeZone:"Asia/Ho_Chi_Minh"});

// Explicit offline permissions representing a service response. Unlisted choices are held.
const demoGrants: Record<string, Record<string, Omit<NonNullable<NonNullable<Snapshot["advice"]>["permission"]>, "planId">>> = {
  SME0009: {
    "P-MB-WC": {release:"eligible", requestLoan:true, shortageVnd:0},
    "P-VPB-REV": {release:"eligible", requestLoan:true, shortageVnd:0}
  },
  SME1091: {
    "P-VPB-FACT": {release:"eligible", requestLoan:true, shortageVnd:0},
    "P-VPB-LIMIT": {release:"conditional", requestLoan:false, shortageVnd:3900741000}
  },
  SME0007: {noncredit:{release:"eligible", requestLoan:false, shortageVnd:null}},
  SME1338: {
    "P-VPB-OD-HDDT": {release:"conditional", requestLoan:false, shortageVnd:320744564}
  }
};

// Only called after a demo owner grants access. Never substitute this for a live response.
function prepare(id:string){
  const c=raw[id as keyof typeof raw] as unknown as AnalyzeResponse;
  const sample=samples[id];
  const d=c.decision;
  const market=c.case_summary.pham_vi_tu_van==="thi_truong";
  if(!d||!c.governance.fingerprint_matches||c.sme_id!==id||
    (!market&&c.case_summary.pham_vi_tu_van!=="chi_vpbank")||d.blended_plan.is_blended)
    throw Error("Unsupported case");
  const eligible=d.eligible_products.filter(p=>market||p.provider==="VPBank");
  const rank=v3Ranking({...c,governance:{...c.governance,consent:{...c.governance.consent,customer_data:true}},
    decision:{...d,eligible_products:eligible,rejected_products:d.rejected_products.filter(p=>market||p.provider==="VPBank")}});
  if(!rank)throw Error("Missing decision");
  const credit=rank.kind==="FINANCE"&&sample.loan>0;
  if(!credit&&rank.kind!=="DO_NOT_BORROW_STRUCTURAL")throw Error("Unsupported recommendation");
  if(credit&&(!rank.preferred||!rank.plans.some(p=>p.id===rank.preferred)))throw Error("Missing primary");
  const plans=credit?rank.plans.map((p,i)=>{
    const option=eligible[i];
    const coverage=option.coverage_pct;
    const label=p.label.includes(option.provider)?p.label:option.provider+" · "+p.label;
    const reason=p.id===rank.preferred?sample.purpose[0]:
      label+" đáp ứng "+coverage.toLocaleString("vi-VN")+"% nhu cầu vốn, dự kiến giải ngân trong "+p.days+" ngày. "+
        (coverage<100?"Cần xác định nguồn bù phần còn thiếu trước khi vay.":"Cần đối chiếu chi phí và nguồn trả trước khi vay.");
    const costs:Record<string,[number,number]>={"P-MB-WC":[229195941,124],"P-VPB-REV":[262160000,124],"P-VPB-FACT":[97923370,54],"P-VPB-OD-HDDT":[4730564,23]};
    const cost=(id==="SME0009"||id==="SME1091"&&p.id==="P-VPB-FACT"||id==="SME1338")?costs[p.id]:undefined;
    return {...p,label,reason,costVnd:cost?.[0],usageDays:cost?.[1]};
  }):[];
  const f:NonNullable<Snapshot["staff"]>={
    plans,preferred:credit?rank.preferred:null,selected:credit?rank.preferred:null,
    excluded:rank.excluded,override:"",comment:"",maker:null,needVnd:sample.need,
    coveragePct:credit?Object.fromEntries(eligible.map(p=>[p.product_id,p.coverage_pct])):{},
    blockers:id==="SME0009"||id==="SME1091"||id==="SME1338"?[sample.warning[0]]:sample.repaymentBlocked?[sample.warning[0]]:[],fixedBlock:!!sample.repaymentBlocked
  };
  const explain=()=>{
    const p=f.plans.find(p=>p.id===f.selected);
    const grant = demoGrants[id]?.[f.selected ?? "noncredit"];
    const permission = {planId:f.selected, ...(grant ?? {release:"blocked" as const, requestLoan:false, shortageVnd:null})};
    return {permission,planId:f.selected,text:p?.reason??sample.purpose[0],traceId:id+"/"+(p?.id??rank.kind),
      summary:p&&{label:p.label,limitVnd:p.limitVnd,days:p.days,ratePct:p.ratePct,costVnd:p.costVnd,usageDays:p.usageDays,source:sample.source[0],risk:sample.warning[0]}};
  };
  const snapshot:Snapshot={caseId:id,role:"rm",version:1,consent:true,visible:false,
    status:"DRAFT",loan:"NONE",staff:f,advice:explain()};
  return {snapshot,explain};
}

export function portfolioCase(id:string,notify:()=>void){
  let model:ReturnType<typeof prepare>|undefined;
  let factory:ReturnType<typeof samplePort>|undefined;
  let withdrawn=false;
  let released="";
  let note="";
  let missing=0;
  const history:Entry[]=[];
  function changed(s:Snapshot,a:Action){
    if(a.type==="SUBMIT")history.push({text:s.advice!.text,note,comment:"",version:s.version,status:s.status});
    if(a.type==="APPROVE"||a.type==="REJECT"||a.type==="REQUEST_CHANGES"){
      Object.assign(history.at(-1)!,{status:s.status,comment:a.comment});
      if(a.type==="APPROVE")released=stamp();
    }
    notify();
  }
  const file={
    history,
    get state(){return model?.snapshot;},
    get withdrawn(){return withdrawn;},
    get report(){
      const s=model?.snapshot;
      if(!s?.visible||!s.consent||s.status!=="APPROVED"||!s.advice||!mayRelease(s.advice))return;
      const advice=s.advice;
      const summary=advice.summary;
      const terms=summary?[summary.label,summary.limitVnd.toLocaleString("vi-VN")+" VND",
        summary.ratePct===null?"—":summary.ratePct.toLocaleString("vi-VN")+"%/năm",summary.days+" ngày"].join(" · "):"";
      const shortage=advice.permission?.shortageVnd;
      const condition=shortage ? "Tư vấn có điều kiện. Nguồn vốn còn thiếu: "+shortage.toLocaleString("vi-VN")+" VND. Chưa thể gửi nhu cầu vay." : "";
      const revision=s.version, authority=factory;
      const usage=summary?.usageDays!==undefined?"Thời gian sử dụng vốn: "+summary.usageDays+" ngày":summary?"Thời gian sử dụng vốn: chưa xác nhận":"";
      const cost=summary?.costVnd!==undefined?"Chi phí ước tính: "+summary.costVnd.toLocaleString("vi-VN")+" VND":summary?"Chi phí: chưa xác nhận; không coi là báo giá":"";
      return {caseId:id,conditional:advice.permission?.release==="conditional",text:[terms,advice.text,usage,cost,"Nguồn trả / cơ sở: "+samples[id].source[0]+(id==="SME1091"&&s.staff?.evidence?" RM đã ghi nhận xác nhận ngày thu trong mô phỏng.":""),"Rủi ro: "+samples[id].warning[0],"Phương án thay thế: "+samples[id].alternative[0],condition].filter(Boolean).join("\n"),version:history.at(-1)!.version,when:released,
        requested:s.loan!=="NONE",request:mayRequest(s)?async()=>{
          if(authority!==factory)throw Error("Quyền đã thay đổi");
          return file.port(owner).send(revision,{type:"REQUEST_LOAN",confirmed:true});
        }:undefined};
    },
    grant(){
      if(model)return;
      model=prepare(id);
      withdrawn=false;
      missing=samples[id].items.filter(row=>!row[3]).length;
      factory=samplePort(model.snapshot,model.explain,changed);
      notify();
    },
    withdraw(){
      if(model){model.snapshot.consent=false; model.snapshot.version++;}
      model=undefined; factory=undefined; withdrawn=true; note=""; released=""; history.length=0;
      notify();
    },
    record(next:string,count:number){note=next;missing=count;},
    port(actor:Actor):WorkflowPort{
      if(!factory)throw Error("No consent");
      const source=factory;
      const api=source(actor);
      return {read:api.read,async send(version,action){
        if(source!==factory)throw Error("Stale session");
        if(action.type==="APPROVE"){
          const s=model!.snapshot, p=s.staff!.plans.find(p=>p.id===s.staff!.selected);
          if(id!=="SME0007"&&(!action.reviewDate||!/^2026-12-\d{2}$/.test(action.reviewDate)||checkSlaLock(id,action.reviewDate,p?.days).blocked))throw Error("SLA blocked");
        }
        if(action.type==="RECHECK"&&id==="SME1091"&&!/^AR-SME1091-0061\|2027-02-11\|.{5,}$/.test(action.evidence))throw Error("Named invoice, date and confirmation reference required");
        if(action.type==="SUBMIT"){
          if(missing)throw Error("Incomplete checklist");
          const s=model!.snapshot;
          const last=history.at(-1);
          if(s.status==="CHANGES_REQUESTED"&&last?.text===s.advice?.text&&note.trim()===last?.note.trim())
            throw Error("Revision required");
        }
        return api.send(version,action);
      }};
    }
  };
  return file;
}
