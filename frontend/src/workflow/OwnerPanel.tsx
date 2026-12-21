import { useState } from "react";
import { Banknote, CalendarDays, Percent, ShieldCheck, Clock3 } from "lucide-react";
import { useMoney } from "../lib/money";
import { useCopy } from "../lib/language";
import type { PanelProps } from "./Workspace";
import { mayRequest, type Advice } from "./contract";

export function Release({advice}:{advice:Advice}){
  const t=useCopy();
  const {short}=useMoney();
  const d=advice.summary;
  return <div className="wf-release">
    {d&&<><h2>{d.label}</h2>
      <dl>{[[Banknote,t("Hạn mức dự kiến","Indicative limit"),short(d.limitVnd)+" VND"],
        [Percent,t("Lãi suất năm","Annual rate"),d.ratePct===null?"—":d.ratePct.toLocaleString(t("vi-VN","en-US"))+"%"],
        [CalendarDays,t("Giải ngân dự kiến","Est. disbursement"),d.days+t(" ngày"," days")]].map(([Icon,label,value])=>
        <div key={String(label)}><dt><Icon size={17}/>{String(label)}</dt><dd>{String(value)}</dd></div>)}</dl></>}
    <p>{advice.text}</p>
    {d&&<><p>{t("Thời gian sử dụng vốn","Usage period")}: {d.usageDays??t("Chưa xác nhận","Unconfirmed")}{d.usageDays!==undefined?" ngày":""}</p><p>{t("Chi phí ước tính","Estimated cost")}: {d.costVnd!==undefined?d.costVnd.toLocaleString("vi-VN")+" VND":t("Chưa xác nhận","Unconfirmed")}</p><p>{d.source}</p><p>{d.risk}</p></>}
    {!!advice.permission?.shortageVnd&&<p className="wf-warn">{t("Số vốn còn thiếu","Uncovered funding")} · {advice.permission.shortageVnd.toLocaleString(t("vi-VN","en-US"))} VND</p>}
  </div>;
}

export function OwnerPanel({s,send}:PanelProps){
  const t=useCopy();
  const [confirm,ask]=useState<"withdraw"|"request"|null>(null);
  const advice=s.visible?s.advice:null;
  return <div className="wf-owner">
    <section className="wf-box">
      <div className="wf-cap">{advice?<ShieldCheck/>:<Clock3/>}{advice?t("Đã qua kiểm duyệt","Reviewed"):t("Chưa có khuyến nghị","No recommendation yet")}</div>
      {advice?<Release advice={advice}/>:<p>{t("Bạn sẽ xem được phương án sau khi nội dung được kiểm duyệt và phát hành.","Your advice will appear after review and release.")}</p>}
    </section>
    <section className="wf-box">
      <h2>{t("Bước tiếp theo","Next step")}</h2>
      {!advice?.planId?<p>{t("Tiếp tục theo dõi dòng tiền. Hiện chưa có đề xuất vay.","Keep monitoring your cash flow. There is no loan proposal here.")}</p>:
      s.loan!=="NONE"?<p>{s.loan==="REQUESTED"?t("Đã gửi nhu cầu. Chờ ngân hàng tiếp nhận.","Request sent. Awaiting bank intake."):t("Ngân hàng đang thẩm định. Chưa có quyết định tín dụng.","Bank appraisal is in progress. No credit decision yet.")}</p>:
      !mayRequest(s)?<p>{t("Bản này chỉ dùng để tham khảo. Chưa thể gửi nhu cầu vay.","This advice is for reference. Financing requests are unavailable.")}</p>:
      <><p>{t("Bạn có thể giữ lại khuyến nghị để tham khảo hoặc đề nghị ngân hàng xem xét.","Keep this advice for reference or ask the bank to review your request.")}</p>
        {!confirm&&<button className="wf-primary" onClick={()=>ask("request")}>{t("Gửi nhu cầu vay","Request financing")}</button>}</>}
      {!confirm&&<button className="wf-link" onClick={()=>ask("withdraw")}>{t("Rút quyền chia sẻ","Withdraw consent")}</button>}
      {confirm&&<div className="wf-confirm"><p>{confirm==="withdraw"?t("Rút quyền sẽ khóa nội dung hồ sơ. Bạn muốn tiếp tục?","Withdrawal locks this case. Continue?"):t("Bạn đồng ý chuyển nhu cầu đến ngân hàng để thẩm định?","Send this request to the bank for appraisal?")}</p>
        <button onClick={()=>ask(null)}>{t("Hủy","Cancel")}</button>
        <button className="wf-primary" onClick={()=>send(confirm==="withdraw"?{type:"WITHDRAW"}:{type:"REQUEST_LOAN",confirmed:true})}>{confirm==="withdraw"?t("Xác nhận rút quyền","Confirm withdrawal"):t("Xác nhận gửi","Confirm request")}</button></div>}
    </section>
  </div>;
}
