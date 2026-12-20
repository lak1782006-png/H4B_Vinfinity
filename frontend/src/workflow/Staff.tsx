import {mayRelease} from "./contract";
import {checkSlaLock} from "../features/demo/mockAdapter";
import { useState } from "react";
import { AlertCircle, ArrowRight, Check, CircleCheck, Sparkles, ShieldCheck } from "lucide-react";
import { useMoney } from "../lib/money";
import { useCopy } from "../lib/language";
import { Release } from "./OwnerPanel";
import type { PanelProps } from "./Workspace";

export function Staff({s,send,actor,requirement}:PanelProps){
  const t=useCopy();
  const {short}=useMoney();
  const f=s.staff;
  const [candidate,pick]=useState(f?.selected);
  const [reason,explain]=useState("");
  const [reviewDate,setReviewDate]=useState("2026-12-03");
  const [verified,verify]=useState(false);
  const [comment,write]=useState("");
  const [evidence,record]=useState("");
  const [confirmedDate,setConfirmedDate]=useState("");
  const named=s.caseId==="SME1091";
  if(!f)return null;
  const checker=actor.role==="credit_checker";
  const editable=!checker&&["DRAFT","CHANGES_REQUESTED"].includes(s.status);
  const pending=checker&&s.status==="PENDING_REVIEW";
  const dirty=candidate!==f.selected;
  const choice=f.plans.find(p=>p.id===f.selected);
  const sla=checkSlaLock(s.caseId,reviewDate||"2026-12-03",choice?.days);
  const suggested=f.plans.find(p=>p.id===f.preferred);
  const scored=f.plans.some(p=>p.score!==null);
  const columns=[t("Phương án","Product"),t("Hạn mức","Limit"),t("Lãi / năm","Rate / year"),t("Giải ngân","Payout"),t("Điểm","Score")].slice(0,scored?5:4);
  if(checker && s.status==="DRAFT")return <div className="wf-inline"><ShieldCheck/>{t("Chưa có bản trình duyệt. RM cần xác minh trước.","Waiting for the RM to verify and submit.")}</div>;
  return <div className="wf-grid">
    <div>
      <section className="wf-box wf-rank" data-scored={scored}>
        <div className="wf-title"><h2>{s.caseId==="SME0007"?t("Phương án không vay","Non-credit plan"):t("Xếp hạng gói vay","Product ranking")}</h2>
          {f.needVnd!==undefined&&<span>{t("Nhu cầu","Need")} <b>{short(f.needVnd)}{f.needVnd>=1000000?" VND":""}</b></span>}</div>
        {f.plans.length>0&&<p>{t("Thứ tự do Rules Engine xác định. Thanh màu thể hiện tỷ lệ đáp ứng.","Ordered by the rules engine. Bars show funding coverage.")}</p>}
        {f.plans.length?<div role="group" aria-label={columns[0]}>
          <div className="wf-row wf-labels" aria-hidden="true">{columns.map(x=><span key={x}>{x}</span>)}</div>
          {f.plans.map((p,i)=>{
            const selected=p.id===candidate;
            const values=[short(p.limitVnd),p.ratePct===null?"—":p.ratePct.toLocaleString(t("vi-VN","en-US"))+"%",p.days+t(" ngày"," days"),p.score??"—"];
            return <label key={p.id} className="wf-row wf-product" data-active={selected}>
              <span className="wf-name">
                {editable&&f.preferred?<input type="radio" name="plan" aria-label={p.label} checked={selected} onChange={()=>{pick(p.id);explain("");verify(false);}}/>:selected?<CircleCheck size={17}/>:null}
                <span><b>{i+1}. {p.label}</b>
                  {p.id===f.preferred&&<small>{t("Hệ thống đề xuất","Engine pick")}</small>}
                  {p.id===f.selected&&p.id!==f.preferred&&<small>{t("RM đã chọn","RM selection")}</small>}
                </span>
              </span>
              {values.slice(0,columns.length-1).map((value,j)=><span key={columns[j+1]}><small>{columns[j+1]}</small>{value}
                {j===0&&f.coveragePct?.[p.id]!==undefined&&<span className="wf-cover"><i><i style={{width:f.coveragePct[p.id]+"%"}}/></i>{f.coveragePct[p.id].toLocaleString(t("vi-VN","en-US"))}%</span>}</span>)}
            </label>;
          })}
        </div>:<p className="wf-inline">{t("Không có gói vay để lựa chọn.","No loan options to select.")}</p>}
        {dirty&&candidate&&<div className="wf-change">
          <p>{f.plans.find(p=>p.id===candidate)?.reason}</p>
          {candidate!==f.preferred&&<label>{t("Lý do đổi gói","Reason for changing product")}<textarea maxLength={600} value={reason} onChange={e=>explain(e.target.value)}/></label>}
          <button className="wf-primary" disabled={candidate!==f.preferred&&!reason.trim()} onClick={()=>send({type:"SELECT",id:candidate,reason})}>{t("Cập nhật phương án","Update selection")}</button>
          <button onClick={()=>pick(f.selected)}>{t("Hủy","Cancel")}</button>
        </div>}
        {f.excluded.length>0&&<details><summary>{t("Gói bị loại","Excluded products")} ({f.excluded.length})</summary>{f.excluded.map(p=><p key={p.id}>{p.id} · {p.reason}</p>)}</details>}
      </section>
      <section className="wf-box wf-ai">
        <div className="wf-cap"><Sparkles size={19}/>{t("AI giải thích","AI explanation")}</div>
        {dirty?<p>{t("Cập nhật phương án để nhận giải thích mới.","Update the selection to refresh the explanation.")}</p>:s.advice?
        <><h2>{choice?.label??t("Quản trị dòng tiền","Cash management")}</h2><p>{s.advice.text}</p>
        <small>{t("Mã tham chiếu","Reference")} · {s.advice.traceId}</small></>:<p>{t("Đang chờ giải thích cho phương án đã chọn.","Waiting for an explanation for this selection.")}</p>}
      </section>
    </div>
    <section className="wf-box wf-review">
      <div className="wf-cap"><ShieldCheck size={20}/>{checker?t("Kiểm duyệt độc lập","Independent review"):t("Xác minh của RM","RM verification")}</div>
      {checker&&<p>{t("Người trình","Submitted by")} · {f.maker} · v{s.reviewVersion??s.version}</p>}
      {f.comment&&<p className="wf-warn">{t("Ý kiến Checker","Checker feedback")} · {f.comment}</p>}
      {dirty?<p>{t("Hoàn tất lựa chọn trước khi xác minh.","Finish your selection before verification.")}</p>:<>
        {f.override&&<div className="wf-warn"><b>{suggested?.label} → {choice?.label}</b><p>{f.override}</p></div>}
        {f.evidence&&<p>{t("Căn cứ bổ sung","Evidence")} · {f.evidence}</p>}
        {s.advice&&<><h3>{t("Nội dung gửi SME","SME preview")}</h3><Release advice={s.advice}/></>}
        {s.advice&&!mayRelease(s.advice)&&<p className="wf-warn">{t("Chưa có quyền phát hành cho phương án này.","Release permission is unavailable for this selection.")}</p>}
        {editable&&!!f.blockers.length?<div className="wf-warn">
          <AlertCircle size={18}/>{f.blockers.map(x=><p key={x}>{x}</p>)}
          {named&&<label>{t("Ngày bên mua xác nhận AR-SME1091-0061","Buyer-confirmed date AR-SME1091-0061")}<input type="date" value={confirmedDate} style={{width:"100%",height:38}} onChange={e=>setConfirmedDate(e.target.value)}/></label>}
          <label>{t("Căn cứ xác minh bổ sung","Additional evidence")}<textarea value={evidence} maxLength={600} onChange={e=>record(e.target.value)}/></label>
          <button disabled={!evidence.trim()||(named&&(confirmedDate!=="2027-02-11"||evidence.trim().length<5))} onClick={()=>send({type:"RECHECK",evidence:named?"AR-SME1091-0061|"+confirmedDate+"|"+evidence.trim():evidence})}>{f.fixedBlock?t("Ghi nhận căn cứ","Record evidence"):t("Gửi đánh giá lại","Request reassessment")}</button>
          {f.fixedBlock&&<p>{t("Bản mẫu chỉ ghi nhận căn cứ. Cần kết quả đánh giá lại từ hệ thống trước khi gửi Checker.","Evidence recorded locally only. A new engine result is required before submission.")}</p>}
        </div>:editable?<>{requirement&&<a className="wf-inline" href="#case-checks" onClick={e=>{e.preventDefault();document.getElementById("case-checks")?.focus();}}>{requirement}</a>}
          <label className="wf-verify"><input type="checkbox" checked={verified} disabled={!s.advice||!!requirement} onChange={e=>verify(e.target.checked)}/>{t("Tôi đã đối chiếu dữ liệu, điều kiện và nội dung gửi SME.","I verified the data, conditions and customer copy.")}</label>
          <button className="wf-primary" disabled={!!requirement||!verified||!mayRelease(s.advice)} onClick={()=>send({type:"SUBMIT",verified:true})}>{t("Gửi Checker","Submit for review")} <ArrowRight size={16}/></button></>:null}
        {pending&&(actor.id===f.maker?<p>{t("Cần người kiểm duyệt khác.","A different reviewer is required.")}</p>:<>
          {sla.applicable&&<div className="wf-warn"><label>AC-08-03 · SLA Lock
            <input type="date" style={{width:"100%",height:38,font:"inherit"}} value={reviewDate} onChange={e=>{setReviewDate(e.target.value);verify(false);}}/></label>
            <p>{reviewDate?t(sla.messageVi,sla.messageEn):t("Cần chọn ngày kiểm tra","Select a date")}</p></div>}
          <label className="wf-verify"><input type="checkbox" checked={verified} disabled={sla.blocked||!reviewDate} onChange={e=>verify(e.target.checked)}/>{t("Đã kiểm tra độc lập phiên bản này","I verified this version independently")}</label>
          <label>{t("Nhận xét khi trả lại hoặc từ chối","Feedback for revision or rejection")}<textarea value={comment} maxLength={600} onChange={e=>write(e.target.value)}/></label>
          <button disabled={!verified||sla.blocked||!reviewDate||!mayRelease(s.advice)} className="wf-primary" onClick={()=>send({type:"APPROVE",comment,reviewDate})}><Check size={17}/>{t("Duyệt và phát hành","Approve and release")}</button>
          <button disabled={!comment.trim()} onClick={()=>send({type:"REQUEST_CHANGES",comment})}>{t("Trả chỉnh sửa","Request changes")}</button>
          <button className="wf-link" disabled={!comment.trim()} onClick={()=>send({type:"REJECT",comment})}>{t("Từ chối","Reject")}</button>
        </>)}
      </>}
    </section>
  </div>;
}
