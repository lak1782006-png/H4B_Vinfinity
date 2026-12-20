import { useMemo, useState } from "react";
import { RotateCcw, BriefcaseBusiness, ShieldCheck, Building2, ListFilter } from "lucide-react";
import { useCopy } from "../lib/language";
import { createDemo, scenarios, type Scenario } from "./demo";
import type { Role, Snapshot } from "./contract";
import { Workspace } from "./Workspace";
import "./workflow.css";

const roles = [
  {role:"rm", id:"rm1", label:"RM", Icon:BriefcaseBusiness},
  {role:"credit_checker", id:"checker1", label:"Checker", Icon:ShieldCheck},
  {role:"sme", id:"owner", label:"SME", Icon:Building2}
] as const;

function sessions(){
  return new Map(scenarios.map(name=>[name,createDemo(name)]));
}
export function WorkflowDemo(){
  const t=useCopy();
  const [cases,setCases]=useState(sessions);
  const [scenario,select]=useState<Scenario>("ranked");
  const [role,switchRole]=useState<Role>("rm");
  const [reset,restart]=useState(false);
  const [epoch,bump]=useState(0);
  const [queue,list]=useState<Snapshot[]>([]);
  const titles:Record<Scenario,string>={
    ranked:t("So sánh gói vay","Compare financing"),
    blocked:t("Thiếu nguồn trả đã xác minh","Unverified repayment"),
    "no-need":t("Không cần vay","No funding needed"),
    ineligible:t("Không có gói phù hợp","No eligible product"),
    "ai-pending":t("Chờ giải thích AI","Waiting for AI"),
    "awaiting-checker":t("Chờ kiểm duyệt","Awaiting review"),
    published:t("Đã phát hành","Released"),
    appraisal:t("Đang thẩm định","Under appraisal")
  };
  const actor=roles.find(a=>a.role===role)!;
  const port=useMemo(()=>cases.get(scenario)!(actor),[cases,scenario,actor]);
  const open=async()=>{
    if(queue.length)return list([]);
    const items=await Promise.all(scenarios.map(name=>cases.get(name)!(actor).read()));
    list(items);
  };
  return <main className="wrap wf">
    <div className="wf-tools">
      <div className="wf-picker">
        <span>{t("Mô phỏng","Demo")}</span>
        <select aria-label={t("Hồ sơ mẫu","Sample case")} value={scenario} onChange={e=>{select(e.target.value as Scenario);restart(false);list([]);}}>
          {scenarios.map((name,i)=><option key={name} value={name}>{String(i+1).padStart(2,"0")} · {titles[name]}</option>)}
        </select>
        <button className="wf-reset" title={t("Đặt lại hồ sơ","Reset case")} aria-label={t("Đặt lại hồ sơ","Reset case")} onClick={()=>{restart(!reset);list([]);}}><RotateCcw size={17}/></button>
      </div>
      <div role="group" aria-label={t("Đổi vai trò mô phỏng","Demo role")} className="wf-roles">
        {roles.map(({role:r,label,Icon})=><button key={r} aria-pressed={r===role} onClick={()=>{switchRole(r);restart(false);list([]);}}><Icon size={16}/>{label}</button>)}
      </div>
    </div>
    {role!=="sme"&&<button className="wf-queue-toggle" aria-expanded={!!queue.length} onClick={()=>{restart(false);void open();}}><ListFilter size={16}/>{t("Danh sách xử lý","Case queue")} · 8</button>}
    {role!=="sme"&&!!queue.length&&<div className="wf-queue">
      {queue.map((item,i)=>{
        const state=item.status;
        const caption=!item.consent?t("Đã khóa","Locked"):state==="REJECTED"?t("Từ chối","Rejected"):
          state==="CHANGES_REQUESTED"?t("Cần chỉnh sửa","Revision needed"):item.staff?.blockers.length?t("Có ngoại lệ","Exception"):
          state==="PENDING_REVIEW"?t("Chờ duyệt","Pending review"):item.loan==="UNDER_APPRAISAL"?t("Đang thẩm định","Under appraisal"):
          item.loan==="REQUESTED"?t("Đã gửi nhu cầu","Requested"):item.visible?t("Đã phát hành","Released"):!item.advice?t("Chờ AI","Waiting for AI"):t("Chờ RM","Awaiting RM");
        return <button key={item.caseId} onClick={()=>{select(scenarios[i]);list([]);}}>
          <span>0{i+1} · {titles[scenarios[i]]}</span><small>{caption}</small></button>;
      })}
    </div>}
    {reset && <div className="wf-inline" role="group">{t("Xóa thay đổi trong hồ sơ mẫu này?","Reset this sample?")}
      <button onClick={()=>restart(false)}>{t("Hủy","Cancel")}</button>
      <button onClick={()=>{setCases(new Map(cases).set(scenario,createDemo(scenario)));bump(n=>n+1);restart(false);}}>{t("Đặt lại","Reset")}</button></div>}
    <div hidden={!!queue.length}><Workspace key={[scenario,role,epoch].join("/")} port={port} actor={actor} onRole={r=>{switchRole(r);restart(false);list([]);}}/></div>
  </main>;
}
