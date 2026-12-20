import { Owner } from "../owner/Owner";
import { Review, type ReviewState } from "./Review";
import { Assistant } from "./Assistant";
import { useState } from "react";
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
  const [states, setStates] = useState<Record<string, ReviewState>>({});
  const [consents, setConsents] = useState<Record<string, GranularConsent>>({});
  return { evidence, record, drafts, save, states, setStates, consents, setConsents };
}
export function Advice({
  id,
  owner, demoTab, demoDelay, onDelay, reviewing = false,
  session,
}: {
  id: string;
  owner: boolean; demoTab?: string; demoDelay?: number; onDelay?: (delay:number)=>void; reviewing?: boolean;
  session: ReturnType<typeof useSampleSession>;
}) {
  const { evidence, record, drafts, save, states, setStates, consents, setConsents } = session;
  const t = useCopy(),
    { short } = useMoney();

  const sent = evidence[id] ?? [];
  function mark(files: string[]) {
    record({ ...evidence, [id]: files });
  }

  const [view, changeView] = useState<"edit" | "preview" | "review">("edit");

  const state = states[id] ?? { versions: [], consent: false };
  const granular: GranularConsent = consents[id] ?? {
    customer_data: state.consent,
    cic_app_c1: state.consent,
    cic_legal_c2: false,
  };
  const last = state.versions.at(-1);
  const locked = !!last && !["changes", "withdrawn"].includes(last.status);
  const checking = reviewing;
  const preview = locked || view === "preview";
  const s = samples[id],
    credit = s.loan > 0;
  const initial = { done: s.items.map((row) => row[3]), note: "" };
  const draft = drafts[id] ?? initial;
  const count = draft.done.filter(Boolean).length;
  function edit(change: Partial<Draft>) {
    save({ ...drafts, [id]: { ...draft, ...change } });
  }
  function saveReview(next: ReviewState) {
    setStates({ ...states, [id]: next });
  }
  function updateGranularConsent(key: keyof GranularConsent) {
    const nextGranular = { ...granular, [key]: !granular[key] };
    setConsents({ ...consents, [id]: nextGranular });
    const requiredOk = nextGranular.customer_data && nextGranular.cic_app_c1;
    if (requiredOk !== state.consent) {
      const when = new Date().toLocaleString("vi-VN", {
        timeZone: "Asia/Ho_Chi_Minh",
      });
      if (state.consent && !requiredOk) {
        edit(initial);
        mark([]);
      }
      saveReview({
        consent: requiredOk,
        versions: state.consent && !requiredOk
          ? state.versions.map((v) =>
              v.withdrawn
                ? v
                : {
                    ...v,
                    withdrawn: when,
                    status:
                      v === last && v.status !== "rejected"
                        ? "withdrawn"
                        : v.status,
                  },
            )
          : state.versions,
      });
    }
  }
  function toggleConsent() {
    const next = !state.consent;
    setConsents({
      ...consents,
      [id]: {
        customer_data: next,
        cic_app_c1: next,
        cic_legal_c2: next ? granular.cic_legal_c2 : false,
      },
    });
    const when = new Date().toLocaleString("vi-VN", {
      timeZone: "Asia/Ho_Chi_Minh",
    });
    if (state.consent) {
      edit(initial);
      mark([]);
    }
    saveReview({
      consent: next,
      versions: state.consent
        ? state.versions.map((v) =>
            v.withdrawn
              ? v
              : {
                  ...v,
                  withdrawn: when,
                  status:
                    v === last && v.status !== "rejected"
                      ? "withdrawn"
                      : v.status,
                },
          )
        : state.versions,
    });
  }
  if (owner)
    return (
      <Owner
        key={id}
        id={id}
        demoTab={demoTab} demoDelay={demoDelay} onDelay={onDelay}
        consent={state.consent}
        granularConsent={granular}
        onToggleGranular={updateGranularConsent}
        sent={sent}
        mark={mark}
        locked={locked}
        toggleConsent={toggleConsent}
        report={
          state.consent &&
          last?.status === "approved" &&
          last.released &&
          !last.withdrawn
            ? {
                text: last.text,
                version: state.versions.length,
                when: last.released,
              }
            : undefined
        }
      />
    );
  const list = credit
    ? t("Chứng từ", "Documents")
    : t("Kế hoạch hành động", "Action plan");
  return (
    <main className="wrap workspace advice">
      <a className="back" href={"#/forecast/" + id}>
        <ArrowLeft />
        {t("Dự báo", "Forecast") + " · " + id}
      </a>
      <div className="row advice-heading">
        <div>
          <div className="kicker">
            {t("Mô phỏng · Số liệu giả định", "Simulation · Illustrative data")}
          </div>
          <h1>
            {checking
              ? t("Kiểm soát tư vấn", "Advice review")
              : locked
                ? t("Hồ sơ đã khóa", "Locked case")
                : preview
                  ? t("Xem trước bản nháp", "Draft preview")
                  : t("Tư vấn và hồ sơ", "Advice and documents")}
          </h1>
        </div>
        <div className="draft-actions">
          <a className="back" href={"#/owner/" + id}>
            {t("Cổng chủ doanh nghiệp", "Owner portal")} ↗
          </a>
          <button
            className="review-toggle"
            onClick={() => {location.hash = (checking ? "#/advice/" : "#/review/") + id;}}
          >
            {checking
              ? t("Về hồ sơ", "Back to case")
              : t("Kiểm soát", "Review")}
            {last && " · V" + state.versions.length}
          </button>
          {!checking && !preview && (
            <Assistant
              key={id}
              id={id}
              note={draft.note}
              append={(note) => edit({ note })}
            />
          )}
          {!checking && !locked && (
            <button
              className="button"
              aria-pressed={preview}
              onClick={() => changeView(preview ? "edit" : "preview")}
            >
              {preview ? <FilePenLine /> : <Eye />}
              {preview
                ? t("Tiếp tục chỉnh sửa", "Continue editing")
                : t("Xem trước", "Preview")}
            </button>
          )}
        </div>
      </div>
      <nav className="tabs" aria-label={t("Hồ sơ mẫu", "Sample cases")}>
        {Object.keys(samples).map((key) => (
          <a
            href={"#/advice/" + key}
            key={key}
            aria-current={key === id ? "page" : undefined}
            onClick={() => changeView("edit")}
          >
            {key}
          </a>
        ))}
      </nav>
      {checking ? (
        <Review
          key={id}
          id={id}
          state={state}
          save={saveReview}
          toggleConsent={toggleConsent}
          granularConsent={granular}
          onToggleGranular={updateGranularConsent}
          draft={draft}
          back={() => { location.hash = "#/advice/" + id; }}
        />
      ) : (
        <>
          {last?.status === "changes" && (
            <p className="risk">
              {t("Yêu cầu sửa", "Changes requested")} · {last.comment}
            </p>
          )}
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
                  {t("Đề xuất vay", "Borrowing")}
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
                    {state.consent && sent.includes(label[0]) && (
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
                    ? t("Dự thảo của RM", "RM draft")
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
        </>
      )}{" "}
    </main>
  );
}
