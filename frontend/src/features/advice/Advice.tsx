import "../../workflow/workflow.css";
import { computeMockFingerprint } from "../demo/mockAdapter";
import { Owner } from "../owner/Owner";
import { maker, checker, portfolioCase } from "../../workflow/portfolio";
import { Workspace } from "../../workflow/Workspace";
import { useEffect, useMemo, useReducer, useRef, useState } from "react";
import { cashcompassApi, type AuditLogResponse } from "../../api/cashcompassApi";
import {
  mirrorConsentToBackend,
  mirrorWorkflowActionToBackend,
  useBackendStatus,
} from "../../api/liveBridge";
import { Assistant } from "./Assistant";
import {
  ArrowLeft,
  ClipboardList,
  Eye,
  FilePenLine,
  RotateCcw,
  TriangleAlert,
} from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { samples } from "./samples";
import "../../styles/advice.css";

type Draft = { done: boolean[]; note: string };
export type GranularConsent = {
  customer_data: boolean;
  cic_app_c1: boolean;
  cic_legal_c2: boolean;
};
export function useSampleSession() {
  const [evidence, record] = useState<Record<string, string[]>>({});
  const [drafts, save] = useState<Record<string, Draft>>({});
  const [,notify]=useReducer((n:number)=>n+1,0);
  const [files]=useState(()=>Object.fromEntries(Object.keys(samples).map(id=>[id,portfolioCase(id,notify)])));
  const [consents,setConsents]=useState<Record<string,GranularConsent>>({});
  return { evidence, record, drafts, save, files,consents,setConsents };
}
export function Advice({
  id,
  owner, demoTab, demoDelay, onDelay, reviewing = false,
  session,
  independentRm = false,
  basePrefix = "",
  onResetRm,
}: {
  id: string;
  owner: boolean; demoTab?: string; demoDelay?: number; onDelay?: (delay:number)=>void; reviewing?: boolean;
  session: ReturnType<typeof useSampleSession>;
  independentRm?: boolean;
  basePrefix?: string;
  onResetRm?: () => void;
}) {
  const { evidence, record, drafts, save, files } = session;
  const t = useCopy(),
    { short } = useMoney();

  const sent = evidence[id] ?? [];
  function mark(files: string[]) {
    record({ ...evidence, [id]: files });
  }

  const [previewMode,previewDraft]=useState(false);
  const [consentView,showOwner]=useState(false);
  const [liveAudit, setLiveAudit] = useState<AuditLogResponse | null>(null);
  const backend = useBackendStatus();
  const file=files[id], current=file.state, consent=!!current;
  const actor=reviewing?checker:maker;
  const port=useMemo(()=>consent&&!owner?file.port(actor):undefined,[file,actor,consent,owner]);
  const locked=!!current&&!["DRAFT","CHANGES_REQUESTED"].includes(current.status);
  const preview=locked||previewMode||reviewing;
  const s=samples[id], credit=s.loan>0;
  const initial={done:s.items.map(row=>row[3]),note:""};
  const draft=drafts[id]??initial;
  const draftNoteRef = useRef(draft.note);
  draftNoteRef.current = draft.note;
  const livePort = useMemo(() => {
    if (!port) return undefined;
    return {
      read: port.read,
      async send(version: number, action: Parameters<typeof port.send>[1]) {
        const next = await port.send(version, action);
        void mirrorWorkflowActionToBackend(id, action, draftNoteRef.current).then((aud) => {
          if (aud) setLiveAudit(aud);
        });
        return next;
      },
    };
  }, [port, id]);
  useEffect(() => {
    let active = true;
    if (!backend.online) {
      setLiveAudit(null);
      return;
    }
    void cashcompassApi
      .getAuditLog(id, "rm")
      .then((aud) => {
        if (active) setLiveAudit(aud);
      })
      .catch(() => {
        if (active) setLiveAudit(null);
      });
    return () => {
      active = false;
    };
  }, [backend.online, id]);
  const count=draft.done.filter(Boolean).length;
  function edit(change:Partial<Draft>){
    const next={...draft,...change};
    file.record(next.note,next.done.filter(v=>!v).length);
    save({...drafts,[id]:next});
  }
  const granular=session.consents[id]??{customer_data:false,cic_app_c1:false,cic_legal_c2:false};
  function changeConsent(next:GranularConsent){
    session.setConsents({...session.consents,[id]:next});
    const allowed=next.customer_data&&next.cic_app_c1;
    if(consent&&!allowed){file.withdraw();edit(initial);mark([]);}
    if(!consent&&allowed){file.grant();showOwner(false);}
    void mirrorConsentToBackend(id, next.customer_data, next.cic_app_c1).then((aud) => {
      if (aud) setLiveAudit(aud);
    });
  }
  function updateGranularConsent(key:keyof GranularConsent){
    if (granular[key] && consent && !window.confirm(t("Rút quyền sẽ khóa tư vấn và xóa bản nháp. Tiếp tục?", "Withdrawal locks advice and clears drafts. Continue?"))) return;
    changeConsent({...granular,[key]:!granular[key],cic_legal_c2:false});
  }
  function toggleConsent(){
    changeConsent({customer_data:!consent,cic_app_c1:!consent,cic_legal_c2:false});
    showOwner(false);
  }
  if(owner)return <Owner key={id} id={id} demoTab={demoTab} demoDelay={demoDelay} onDelay={onDelay}
    granularConsent={granular} onToggleGranular={updateGranularConsent} consent={consent} sent={sent} mark={mark} locked={locked} toggleConsent={toggleConsent} report={file.report}/>;
  const last=file.history.at(-1);
  const requirement=count<s.items.length?t("Đối chiếu chứng từ và công việc","Check documents and tasks")+" · "+count+"/"+s.items.length:
    current?.status==="CHANGES_REQUESTED"&&last?.text===current.advice?.text&&last?.note.trim()===draft.note.trim()?
      t("Cập nhật phương án hoặc ghi chú xử lý","Revise the selection or response"):undefined;
  const ownerUrl = "#" + basePrefix + "/owner/" + id + (current?.visible ? "?tab=report" : "");
  const statusLabel:Record<string,string>={
    PENDING_REVIEW:t("Chờ duyệt","Pending"),
    APPROVED:t("Đã phát hành","Released"),
    REJECTED:t("Đã từ chối","Rejected"),
    CHANGES_REQUESTED:t("Trả chỉnh sửa","Changes requested")
  };
  const list = credit
    ? t("Chứng từ", "Documents")
    : t("Kế hoạch hành động", "Action plan");
  return (
    <main className="wrap rm-case">
      <div className="rm-links">
        <a className="back" href={"#" + basePrefix + "/forecast/" + id}><ArrowLeft size={16}/>{t("Dự báo","Forecast")} · {id}</a>
        <a href="#/rm">{t("Danh mục RM","RM portfolio")}</a>
        {independentRm ? (
          onResetRm && (
            <button type="button" className="rg-reset-btn" onClick={onResetRm}>
              <RotateCcw size={14} aria-hidden="true" />
              {t("Đặt lại phiên RM", "Reset RM session")}
            </button>
          )
        ) : (
          <a href={ownerUrl}>{t("Cổng chủ doanh nghiệp","Owner portal")} ↗</a>
        )}
      </div>
      {independentRm && (
        <p className="wf-session-tag">
          {t(
            "Phiên RM & Checker độc lập · Dữ liệu mẫu · Doanh nghiệp đã chia sẻ từ trước · Không ảnh hưởng tour SME.",
            "Independent RM & Checker session · Sample data · Shared by business beforehand · Isolated from SME tour.",
          )}
        </p>
      )}
      {!independentRm && basePrefix && (
        <p className="wf-session-tag wf-session-linked">
          {t(
            "Demo liên thông (SME → RM → Checker → SME) · Tách biệt với hai trải nghiệm độc lập.",
            "Linked demo (SME → RM → Checker → SME) · Separate from the two independent flows.",
          )}{" "}
          {onResetRm && (
            <button type="button" className="rg-reset-btn" onClick={onResetRm}>
              {t("Đặt lại phiên liên thông", "Reset linked session")}
            </button>
          )}
        </p>
      )}
      <div className="wf">
        <div className="wf-tools">
          <div className="rm-id"><small>{t("Hồ sơ mô phỏng","Sample file")} · {id} · {s.scope==="market"?t("Thị trường","Market"):"VPBank"}</small><h2>{t(...s.title)}</h2></div>
          <div className="wf-roles" role="group" aria-label={t("Vai trò mô phỏng","Simulated roles")}>
            <button type="button" aria-pressed={!reviewing&&!consentView} onClick={()=>{showOwner(false);location.hash="#" + basePrefix + "/advice/"+id;}}>RM</button>
            <button type="button" aria-pressed={reviewing&&!consentView} onClick={()=>{showOwner(false);location.hash="#" + basePrefix + "/review/"+id;}}>Checker</button>
            {!independentRm && <button type="button" aria-pressed={consentView} onClick={()=>showOwner(true)}>SME</button>}
          </div>
        </div>
        <nav className="rm-switch" aria-label={t("Hồ sơ mẫu","Sample cases")}>
          {Object.keys(samples).map(key=><a href={"#" + basePrefix + (reviewing?"/review/":"/advice/")+key} key={key} aria-current={key===id?"page":undefined}>{key}</a>)}
        </nav>
        {consentView?<div className="wf-inline">
          <span>{t("Vai trò chủ doanh nghiệp","Business owner")} · {id}<br/>{!consent&&t("Cho phép sử dụng dữ liệu mẫu để phân tích, xếp hạng và kiểm duyệt khuyến nghị?","Allow sample data to be used for analysis, ranking and review?")}</span>
          <div style={{display:"grid",gap:10,flexBasis:"100%"}}>
            {(["customer_data","cic_app_c1"] as const).map(key=><label key={key} style={{display:"flex",gap:8,alignItems:"center"}}><input type="checkbox" checked={granular[key]} onChange={()=>updateGranularConsent(key)}/>{key==="customer_data"?t("Xử lý dữ liệu dòng tiền","Cash flow data"):key==="cic_app_c1"?t("Tra cứu CIC (C1)","CIC inquiry (C1)"):t("CIC (C2) · Tùy chọn","CIC (C2) · Optional")}</label>)}
            <small>{t("Cần quyền dữ liệu dòng tiền và C1 để tư vấn. Nút đồng ý bật hai quyền này.","Advice requires cash flow and C1 permissions. Grant consent enables both.")}</small>
          </div>
          {current?.visible&&<a href={ownerUrl}>{t("Xem tư vấn","View advice")} ↗</a>}
          <button onClick={()=>{if(!consent||window.confirm(t("Rút quyền và khóa tư vấn?","Withdraw access and lock advice?")))toggleConsent();}}>
            {consent?t("Rút đồng ý","Withdraw consent"):t("Đồng ý sử dụng dữ liệu","Grant consent")}</button>
        </div>:!port?<div className="rm-consent">
          <h1>{t("Xác nhận quyền dữ liệu","Confirm data access")}</h1>
          <p>{file.withdrawn?t("Đã rút quyền. Cần cấp lại và duyệt từ đầu.","Withdrawn. New consent and review required."):t("Cần SME đồng ý chia sẻ dữ liệu để xem xếp hạng.","SME consent is required to see the ranking.")}</p>
          {independentRm ? (
            onResetRm && (
              <button type="button" className="wf-primary" onClick={onResetRm}>
                {t("Khởi tạo lại phiên RM mẫu", "Reset sample RM session")}
              </button>
            )
          ) : (
            <button type="button" className="wf-primary" onClick={()=>showOwner(true)}>{t("Chuyển sang SME","Switch to SME")}</button>
          )}
        </div>:<Workspace key={actor.role} port={livePort ?? port} actor={actor} requirement={requirement} independentRm={independentRm}
          onGoToChecks={()=>{document.getElementById("case-checks")?.scrollIntoView({block:"start"});document.getElementById("case-checks")?.focus();}}
          onRole={role=>{location.hash=role==="sme"?ownerUrl:"#" + basePrefix + (role==="rm"?"/advice/":"/review/")+id;}}/>}
        {port&&!consentView&&file.history.length>0&&<div className="ledger">
          {file.history.map((entry,i)=><details key={entry.version}><summary>{t("Bản trình","Submission")} {i+1} · {statusLabel[entry.status]}</summary>
          <small className="cc-mono">V{entry.version} · {computeMockFingerprint(JSON.stringify([id,entry.version,entry.text,entry.note]))}</small><p>{entry.text}</p><p>RM · {entry.note||"—"}</p>{entry.comment&&<p>Checker · {entry.comment}</p>}</details>)}
        </div>}
        {backend.online && liveAudit && (
          <div className="ledger">
            <details>
              <summary className="cc-mono">
                Live FastAPI ({backend.health?.version}) · Audit SHA-256:{" "}
                {liveAudit.chain_valid ? t("HỢP LỆ", "VALID") : t("KHÔNG HỢP LỆ", "INVALID")} (
                {liveAudit.entries.length} {t("bản ghi", "entries")})
              </summary>
              {liveAudit.entries.slice(-8).map((entry) => (
                <p key={entry.seq} className="cc-mono" style={{ fontSize: 12 }}>
                  #{entry.seq} [{entry.timestamp}] <b>{entry.action}</b> ({entry.actor_id}) ·{" "}
                  {entry.entry_hash.slice(0, 12)}…
                </p>
              ))}
            </details>
          </div>
        )}
      </div>
      {consent&&!consentView&&(!reviewing||current?.status!=="DRAFT")&&<div className="workspace advice" id="case-checks" tabIndex={-1}>
        <div className="row advice-heading">
          <h2>{t("Đối chiếu hồ sơ gốc","Original file checks")}</h2>
          <div className="draft-actions">
            {!preview&&<Assistant key={id+"-"+current?.version+"-"+current?.advice?.planId} id={id} selectedAdvice={current?.advice} note={draft.note} append={note=>edit({note})}/>}
            {!locked&&!reviewing&&<button className="button" onClick={()=>previewDraft(!previewMode)}>
              {previewMode?<FilePenLine/>:<Eye/>}{previewMode?t("Tiếp tục chỉnh sửa","Continue editing"):t("Xem trước","Preview")}
            </button>}
          </div>
        </div>
          <div className="advice-grid">
            <article className="card">
              <div className="advice-stamp">
                {id} ·{" "}
                {locked
                  ? t("Chỉ đọc", "Read only")
                  : t("Bản nháp nội bộ", "Internal draft")}
              </div>
              <h2>{t(...s.title)}</h2>
              <div className="option-stats">
                <div>
                  {t("Nhu cầu", "Funding need")}
                  <strong>{short(s.need)}</strong>
                </div>
                <div>
                  {t("Đề xuất ban đầu", "Initial proposal")}
                  <strong>{short(s.loan)}</strong>
                </div>
                <div>
                  {t("Ngày cần vốn", "Need date")}
                  <strong>{s.due}</strong>
                </div>
              </div>
              <h3>
                {credit
                  ? t("Mục đích sử dụng vốn", "Use of funds")
                  : t("Lý do không vay", "Why avoid borrowing")}
              </h3>
              <p>{t(...s.purpose)}</p>
              <h3>
                {credit
                  ? t("Nguồn trả dự kiến", "Repayment source")
                  : t("So sánh cuối tuần 26", "End of week 26")}
              </h3>
              <p>{t(...s.source)}</p>
              <div className="risk">
                <TriangleAlert />
                <span>{t(...s.warning)}</span>
              </div>
              <h3>
                {credit
                  ? t("Phương án thay thế", "Alternative")
                  : t("Việc ưu tiên", "Priorities")}
              </h3>
              <p>{t(...s.alternative)}</p>
            </article>
            <aside className="card">
              <div className="row">
                <h2>
                  <ClipboardList />
                  {list}
                </h2>
                <b aria-live="polite">
                  {count}/{s.items.length}
                </b>
              </div>
              <progress value={count} max={s.items.length} aria-label={list} />
              <small>
                {t(
                  "Phụ trách · hạn dự kiến năm 2026",
                  "Assigned to · due in 2026",
                )}
              </small>
              {s.items.map(([label, owner, date], i) => (
                <label className="task" key={i}>
                  <input
                    type="checkbox"
                    disabled={preview}
                    checked={draft.done[i]}
                    onChange={() =>
                      edit({
                        done: draft.done.map((v, j) => (j === i ? !v : v)),
                      })
                    }
                  />
                  <span>
                    {t(...label)}
                    {consent && sent.includes(label[0]) && (
                      <small className="evidence">
                        {draft.done[i]
                          ? t("Đã đối chiếu bản mẫu", "Sample checked")
                          : t(
                              "Đã nhận mẫu · Chờ đối chiếu",
                              "Sample received · Awaiting review",
                            )}
                      </small>
                    )}
                    <small>
                      {owner} · {date}
                    </small>
                  </span>
                </label>
              ))}
              <h3>
                <label htmlFor="rm-note">
                  {credit
                    ? t("Ghi chú nội bộ của RM", "Internal RM notes")
                    : t("Ghi chú theo dõi", "Follow-up note")}
                </label>
              </h3>
              {preview ? (
                <p className="draft-note">
                  {draft.note.trim() || t("Chưa ghi chú", "No notes yet")}
                </p>
              ) : (
                <>
                  <textarea
                    id="rm-note"
                    maxLength={1200}
                    value={draft.note}
                    onChange={(e) => edit({ note: e.target.value })}
                    placeholder={t(
                      "Ghi nội dung cần xác minh và bước tiếp theo…",
                      "Record evidence to verify and next steps…",
                    )}
                  />
                  <div className="row">
                    <button className="back" onClick={() => { if (window.confirm(t("Xóa ghi chú và đặt lại danh sách kiểm tra của hồ sơ này?", "Clear notes and reset this checklist?"))) edit(initial); }}>
                      <RotateCcw />
                      {t("Đặt lại hồ sơ", "Reset case")}
                    </button>
                    <small>{draft.note.length}/1200</small>
                  </div>
                </>
              )}
              <p className="draft-info">
                {t(
                  "Chỉ lưu tạm khi chuyển giữa bốn hồ sơ mẫu. Tải lại trang sẽ xóa thay đổi. Đánh dấu không xác minh chứng từ hay gửi duyệt.",
                  "Changes stay while switching sample cases and clear on reload. Ticks do not verify evidence or submit a review.",
                )}
              </p>
            </aside>
          </div>
        <a className="back" href={"#" + basePrefix + "/advice/"+id} onClick={e=>{e.preventDefault();document.querySelector<HTMLElement>(".wf-review")?.scrollIntoView({block:"center"});}}>{t("Quay lại xác minh","Back to verification")} ↑</a>
      </div>}
    </main>
  );
}
