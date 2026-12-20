import { useEffect, useRef, useState } from "react";
import { ArrowRight, Check, LockKeyhole } from "lucide-react";
import type { Action, Actor, Role, Snapshot, WorkflowPort } from "./contract";
import { useCopy } from "../lib/language";
import { Staff } from "./Staff";
import { OwnerPanel } from "./OwnerPanel";

export type PanelProps={s:Snapshot; send:(a:Action)=>void; actor:Actor; requirement?:string};
type Props={port:WorkflowPort;actor:Actor;onRole?:(role:Role)=>void;requirement?:string};
export function Workspace({port,actor,onRole,requirement}:Props){
  const t=useCopy();
  const [s,set]=useState<Snapshot>();
  const [busy,wait]=useState(false);
  const [error,fail]=useState(false);
  const [retry,refresh]=useState(0);
  const lock=useRef(false);
  useEffect(()=>{
    let active=true;
    set(undefined);
    fail(false);
    port.read().then(value=>{if(active)set(value);},()=>{if(active)fail(true);});
    return ()=>{active=false;};
  },[port,retry]);
  const send=async(action:Action)=>{
    if(!s || lock.current)return;
    lock.current=true;
    wait(true);
    try {set(await port.send(s.version,action));}
    catch {set(undefined);fail(true);}
    finally {lock.current=false;wait(false);}
  };
  if(error)return <div role="alert" className="wf-inline">{t("Không thể đồng bộ. Tải lại để kiểm tra phiên bản mới.","Sync failed. Reload the latest version.")}<button onClick={()=>refresh(n=>n+1)}>{t("Tải lại","Reload")}</button></div>;
  if(!s)return <p role="status">{t("Đang tải hồ sơ…","Loading case…")}</p>;
  if(!s.consent)return <div className="wf-inline" role="status"><LockKeyhole/>{t("Đã rút quyền. Hồ sơ không còn hiển thị.","Access withdrawn. This case is locked.")}</div>;
  const owner=actor.role==="sme", checker=actor.role==="credit_checker";
  const approved=s.status==="APPROVED", pending=s.status==="PENDING_REVIEW";
  const stage=s.loan==="UNDER_APPRAISAL"?5:s.loan==="REQUESTED"?4:s.visible?3:pending||approved?2:s.advice?1:0;
  const steps=(s.caseId==="SME0007"||s.advice?.permission?.release==="conditional")?(owner?[t("Khuyến nghị","Advice")]:[t("Phân tích & AI","Analysis & AI"),t("RM xác minh","RM verification"),t("Kiểm duyệt","Review"),t("SME nhận","Release")]):owner?[t("Khuyến nghị","Advice"),t("Gửi nhu cầu","Request"),t("Thẩm định","Appraisal")]:
    [t("Phân tích & AI","Analysis & AI"),t("RM xác minh","RM verification"),t("Kiểm duyệt","Review"),t("SME nhận","Release"),t("Gửi nhu cầu","Request"),t("Thẩm định","Appraisal")];
  const active=owner?stage-3:stage;
  const status=s.status==="REJECTED"?t("Đã từ chối","Rejected"):s.status==="CHANGES_REQUESTED"?t("Cần chỉnh sửa","Changes requested"):
    s.loan==="UNDER_APPRAISAL"?t("Đang thẩm định","Under appraisal"):s.loan==="REQUESTED"?t("Đã gửi nhu cầu","Request sent"):
    s.visible?t("Đã phát hành","Released"):owner?t("Chưa phát hành","Not released"):pending?t("Chờ Checker","Pending review"):
    approved?t("Chờ phát hành","Awaiting release"):s.staff?.blockers.length?t("Cần xác minh","Verification needed"):t("Bản nháp","Draft");
  const next=pending&&!checker&&!owner?"credit_checker":s.visible&&!owner?"sme":checker&&s.status==="CHANGES_REQUESTED"?"rm":null;
  return <>
    <div className="wf-heading"><h1>{owner?t("Khuyến nghị của bạn","Your recommendation"):checker?t("Kiểm duyệt khuyến nghị","Review recommendation"):t("Phương án tài trợ","Funding options")}</h1>
    <span role="status">{owner&&!s.visible?t("Chưa phát hành","Not released"):status}</span></div>
    <ol className="wf-track">{steps.map((label,i)=><li key={label} aria-current={i===active?"step":undefined} data-done={i<active}><b>{i<active?<Check size={14}/>:i+1}</b>{label}</li>)}</ol>
    {onRole&&next&&<div className="wf-inline">{t("Tiếp tục mô phỏng với vai trò tiếp theo.","Continue the demo as the next participant.")}
      <button onClick={()=>onRole(next)}>{t("Chuyển sang","Switch to")} {next==="credit_checker"?"Checker":next.toUpperCase()} <ArrowRight size={15}/></button></div>}
    <fieldset className="wf-field" disabled={busy} aria-busy={busy} key={s.version}>
      {owner?<OwnerPanel s={s} actor={actor} send={send}/>:<Staff s={s} actor={actor} send={send} requirement={requirement}/>}
    </fieldset>
    {!owner&&!s.advice&&<button onClick={()=>refresh(n=>n+1)}>{t("Kiểm tra lại","Refresh")}</button>}
    <p className="wf-note">{t("Khuyến nghị không phải quyết định phê duyệt khoản vay.","A recommendation is not a loan approval.")}</p>
  </>;
}
