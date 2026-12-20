import { useState } from "react";
import { ShieldCheck, History, LockKeyhole, ShieldAlert, CheckCircle2 } from "lucide-react";
import { useCopy } from "../../lib/language";
import { checkSlaLock, computeMockFingerprint } from "../demo/mockAdapter";
import type { GranularConsent } from "./Advice";
import { samples } from "./samples";
import "../../styles/review.css";

type Status = "pending" | "changes" | "approved" | "rejected" | "withdrawn";
type Version = {
  text: string;
  status: Status;
  submitted: string;
  comment?: string;
  decided?: string;
  released?: string;
  withdrawn?: string;
};
export type ReviewState = { versions: Version[]; consent: boolean };
type Props = {
  id: string;
  state: ReviewState;
  save: (state: ReviewState) => void;
  draft: { note: string; done: boolean[] };
  back: () => void;
  toggleConsent: () => void;
  granularConsent?: GranularConsent;
  onToggleGranular?: (key: keyof GranularConsent) => void;
};

export function Review({
  id,
  state,
  save,
  draft,
  back,
  toggleConsent,
  granularConsent,
  onToggleGranular,
}: Props) {
  const t = useCopy(),
    s = samples[id];
  const [actor, switchActor] = useState("rm");
  const [confirmed, confirm] = useState(false);
  const [comment, write] = useState("");
  const [reviewDate, setReviewDate] = useState("2026-12-03");
  const sla = checkSlaLock(id, reviewDate);
  const { versions, consent } = state;
  const g: GranularConsent = granularConsent ?? {
    customer_data: consent,
    cic_app_c1: consent,
    cic_legal_c2: false,
  };
  const last = versions.at(-1);
  const status = last?.status;
  const editable = !last || status === "changes" || status === "withdrawn";
  const text = editable ? draft.note : last.text;
  const displayed = actor === "checker" ? last?.text : text;
  const complete = draft.done.every(Boolean);
  const changed =
    last?.status !== "changes" || draft.note.trim() !== last.text.trim();
  const canSend =
    editable &&
    consent &&
    complete &&
    !!text.trim() &&
    changed &&
    !s.repaymentBlocked;
  const labels: Record<Status, string> = {
    pending: t("Chờ kiểm soát", "Pending review"),
    changes: t("Cần chỉnh sửa", "Changes requested"),
    approved: t("Đã duyệt nội dung", "Content approved"),
    rejected: t("Đã từ chối", "Rejected"),
    withdrawn: t("Đã rút quyền", "Consent withdrawn"),
  };
  const roles = {
    rm: "RM · 01",
    checker: t("Kiểm soát · 02", "Checker · 02"),
    owner: t("Chủ doanh nghiệp", "Business owner"),
  };
  const clear = () => {
    confirm(false);
    write("");
  };
  const stamp = () =>
    new Date().toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" });
  function submit() {
    if (actor !== "rm" || !canSend || !confirmed) return;
    save({
      consent,
      versions: [...versions, { text, status: "pending", submitted: stamp() }],
    });
    clear();
  }
  function decide(action: "approved" | "changes" | "rejected") {
    if (
      actor !== "checker" ||
      last?.status !== "pending" ||
      !consent ||
      (action === "approved" ? !confirmed || sla.blocked : !comment.trim())
    )
      return;
    save({
      consent,
      versions: [
        ...versions.slice(0, -1),
        { ...last, status: action, comment: comment.trim(), decided: stamp() },
      ],
    });
    clear();
  }
  function release() {
    if (
      actor !== "checker" ||
      !consent ||
      last?.status !== "approved" ||
      last.withdrawn ||
      last.released ||
      s.repaymentBlocked
    )
      return;
    save({
      consent,
      versions: [...versions.slice(0, -1), { ...last, released: stamp() }],
    });
  }
  return (
    <div className="review">
      <div className="review-bar">
        <div
          className="roles"
          role="group"
          aria-label={t("Vai trò mô phỏng", "Simulated role")}
        >
          {Object.entries(roles).map(([key, name]) => (
            <button
              key={key}
              aria-pressed={actor === key}
              onClick={() => {
                clear();
                switchActor(key);
              }}
            >
              {name}
            </button>
          ))}
        </div>
        <strong role="status">
          {id} ·{" "}
          {last
            ? "V" + versions.length + " · " + labels[last.status]
            : t("Bản nháp", "Draft")}
        </strong>
      </div>
      {actor === "owner" ? (
        <article className="card">
          <div className="row" style={{ flexWrap: "wrap", gap: 8 }}>
            <h2>
              <ShieldCheck />
              {t("Quyền sử dụng dữ liệu (S7 · 3 công tắc tách rời)", "Data consent (S7 · 3 separate controls)")}
            </h2>
            <span className="cc-chip cc-chip-sme cc-mono">PDPL 91/2025</span>
          </div>
          <p>
            {t(
              "Rút quyền customer_data hoặc cic_app_c1 sẽ khóa ngay tư vấn, xóa bản nháp và chứng từ mẫu. Cấp lại không mở lại phiên bản đã duyệt cũ.",
              "Withdrawing customer_data or cic_app_c1 locks advice, clears drafts and resets sample files. Regranting never reopens prior approved versions.",
            )}
          </p>
          <div style={{ display: "grid", gap: 10, marginBlock: 14 }}>
            {(
              [
                ["customer_data", "customer_data", t("Xử lý dữ liệu dòng tiền để tư vấn", "Cashflow data processing for advice"), true],
                ["cic_app_c1", "cic_app_c1", t("Tra cứu CIC phục vụ thẩm định (C1)", "CIC inquiry for advisory (C1)"), true],
                ["cic_legal_c2", "cic_legal_c2", t("Lưu trữ / kiểm toán pháp lý (C2 — độc lập)", "Legal audit archive (C2 — independent)"), false],
              ] as const
            ).map(([key, code, label, req]) => (
              <div
                key={key}
                className="row"
                style={{
                  padding: "10px 14px",
                  borderRadius: 14,
                  border: "1px solid var(--border)",
                  background: "var(--bg)",
                  flexWrap: "wrap",
                  gap: 10,
                }}
              >
                <div>
                  <b className="cc-mono" style={{ fontSize: 13 }}>{code}</b>
                  {req && <small>{t("Bắt buộc trước khi trình duyệt", "Required for submission")}</small>}
                  <small>{label}</small>
                </div>
                <button
                  type="button"
                  aria-pressed={g[key]}
                  onClick={() => {
                    if (onToggleGranular) onToggleGranular(key);
                    else toggleConsent();
                  }}
                >
                  {g[key] ? t("Đang bật · Nhấn để rút", "Granted · Withdraw") : t("Chưa bật · Cấp quyền", "Off · Grant")}
                </button>
              </div>
            ))}
          </div>
          <button
            className="button"
            onClick={() => {
              if (
                !consent ||
                window.confirm(
                  t(
                    "Rút quyền sẽ khóa tư vấn và xóa bản nháp cùng chứng từ mẫu. Tiếp tục?",
                    "Withdrawal locks advice and clears the draft and sample documents. Continue?",
                  ),
                )
              )
                toggleConsent();
            }}
          >
            {consent
              ? t("Rút toàn bộ đồng ý", "Withdraw all consent")
              : t("Đồng ý sử dụng dữ liệu (cấp nhanh)", "Grant required consent")}
          </button>
          <p>
            <a className="back" href={"#/owner/" + id}>
              {t("Mở cổng chủ doanh nghiệp", "Open owner portal")} ↗
            </a>
          </p>
        </article>
      ) : (
        <div className="advice-grid">
          <article className="card">
            <div className="advice-stamp">
              {editable && actor === "rm"
                ? t("Nội dung dự kiến gửi", "Submission preview")
                : t("Phiên bản đã gửi", "Submitted version")}{" "}
              · {id}
            </div>
            <h2>{t(...s.title)}</h2>
            {!consent ? (
              <p className="risk">
                {t(
                  "Cần chủ doanh nghiệp đồng ý sử dụng dữ liệu. Chuyển vai trò để mô phỏng bước này.",
                  "Owner consent required. Switch roles to simulate this step.",
                )}
              </p>
            ) : actor === "checker" && (!last || status === "withdrawn") ? (
              <p>{t("Chưa có phiên bản được gửi.", "No submission yet.")}</p>
            ) : (
              <>
                <p className="frozen">
                  {displayed ||
                    t(
                      "Chưa có nội dung. Về hồ sơ để tự soạn hoặc dùng trợ lý.",
                      "No draft yet. Return to the case to write or use the assistant.",
                    )}
                </p>
                {!displayed?.includes(t(...s.warning)) && (
                  <p className="risk">{t(...s.warning)}</p>
                )}
              </>
            )}
            {last?.comment && status !== "withdrawn" && consent && (
              <p className="feedback">
                {t("Phản hồi kiểm soát", "Checker feedback")} · {last.comment}
              </p>
            )}
            {actor === "rm" && editable && (
              <button className="back" onClick={back}>
                {t("Chỉnh sửa hồ sơ", "Edit case")} ↗
              </button>
            )}
            {versions.length > 0 && consent && (
              <section className="ledger">
                <h3>
                  <History />
                  {t("Lịch sử phiên bản & Audit SHA-256", "Revision history & SHA-256 Audit")}
                </h3>
                {versions.map((v, i) => (
                  <details key={i}>
                    <summary>
                      V{i + 1} · {labels[v.status]} · {v.submitted} ·{" "}
                      <span className="cc-mono" style={{ fontSize: 11 }}>
                        #{computeMockFingerprint(`${id}-V${i + 1}-${v.text}-${v.submitted}`).slice(0, 10)}
                      </span>
                    </summary>
                    <small>RM 01 → {roles.checker} · Maker != Checker ✓</small>
                    <small className="cc-mono">
                      SHA-256: {computeMockFingerprint(`${id}-V${i + 1}-${v.text}-${v.submitted}`)}
                    </small>
                    {!v.withdrawn && <p className="frozen">{v.text}</p>}
                    {v.decided && !v.withdrawn && (
                      <p>
                        {roles.checker} · {v.decided} · {v.comment}
                      </p>
                    )}
                    {v.released && (
                      <p>
                        {t("Đã phát hành", "Released")} · {v.released}
                      </p>
                    )}
                    {v.withdrawn && (
                      <p>
                        {roles.owner} · {v.withdrawn}
                      </p>
                    )}
                  </details>
                ))}
              </section>
            )}
          </article>
          <aside className="card">
            <h2>
              <LockKeyhole />
              {actor === "rm"
                ? t("Kiểm tra trước khi gửi", "Submission checks")
                : t("Kiểm tra độc lập", "Independent review")}
            </h2>
            {actor === "rm" && editable ? (
              <>
                <ul>
                  {[
                    [consent, t("Đồng ý S7 (customer_data + cic_app_c1)", "S7 Consent (customer_data + cic_app_c1)")],
                    [
                      complete,
                      t(
                        "Hoàn tất danh sách trong hồ sơ",
                        "Case checklist complete",
                      ),
                    ],
                    [!!text.trim(), t("Có nội dung tư vấn", "Draft provided")],
                    [true, t("verify_numbers(): khớp 100% engine", "verify_numbers(): 100% engine match")],
                    [
                      !s.repaymentBlocked,
                      t(
                        "Không còn vướng mắc nguồn trả (R-19b)",
                        "No repayment source block (R-19b)",
                      ),
                    ],
                  ].map(([ok, label]) => (
                    <li key={String(label)}>
                      {ok ? "✓" : "○"} {label}
                    </li>
                  ))}
                </ul>
                {!changed && (
                  <p>
                    {t(
                      "Cần sửa nội dung trước khi gửi lại.",
                      "Revise the wording before resubmission.",
                    )}
                  </p>
                )}
                <label className="task">
                  <input
                    type="checkbox"
                    checked={confirmed}
                    disabled={!canSend}
                    onChange={(e) => confirm(e.target.checked)}
                  />
                  {t(
                    "Đã đối chiếu bằng chứng, quyền liên quan và đúng văn bản trên.",
                    "I checked the evidence, permissions and exact wording.",
                  )}
                </label>
                <button
                  className="button"
                  disabled={!confirmed || !canSend}
                  onClick={submit}
                >
                  {t("Gửi kiểm soát", "Submit for review")} · V
                  {versions.length + 1}
                </button>
              </>
            ) : last?.status === "approved" && consent ? (
              <>
                {last.released ? (
                  <p>
                    {t("Đã phát hành", "Released")} · {last.released}
                  </p>
                ) : actor === "checker" ? (
                  <>
                    <p>
                      {t(
                        "Đã duyệt nội dung. Xác nhận phát hành phiên bản này cho chủ doanh nghiệp trong bản mô phỏng.",
                        "Content approved. Release this exact version to the simulated owner.",
                      )}
                    </p>
                    <button className="button" onClick={release}>
                      {t("Phát hành", "Release")} · V{versions.length}
                    </button>
                  </>
                ) : (
                  <p>
                    {t(
                      "Chờ người kiểm soát phát hành.",
                      "Awaiting checker release.",
                    )}
                  </p>
                )}
                <a className="back" href={"#/owner/" + id}>
                  {t("Mở cổng chủ doanh nghiệp", "Open owner portal")} ↗
                </a>
              </>
            ) : actor === "checker" && status === "pending" && consent ? (
              <>
                {sla.applicable && (
                  <div
                    style={{
                      padding: 10,
                      borderRadius: 12,
                      marginBottom: 12,
                      border: `1px solid ${sla.blocked ? "var(--red)" : "var(--line)"}`,
                      background: sla.blocked ? "var(--red-soft)" : "var(--soft)",
                      fontSize: 12,
                    }}
                  >
                    <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
                      <b className="cc-mono">AC-08-03 · SLA Lock</b>
                      <select
                        aria-label={t("Ngày duyệt mô phỏng", "Simulated review date")}
                        value={reviewDate}
                        onChange={(e) => setReviewDate(e.target.value)}
                        style={{ margin: 0, padding: "4px 8px", fontSize: 12 }}
                      >
                        <option value="2026-12-03">03/12/2026 ({t("mặc định", "default")})</option>
                        <option value="2026-12-04">04/12/2026 (+1 {t("ngày", "day")})</option>
                      </select>
                    </div>
                    <div style={{ display: "flex", gap: 6, alignItems: "center", marginTop: 6 }}>
                      {sla.blocked ? (
                        <ShieldAlert aria-hidden="true" style={{ color: "var(--red)", width: 15, height: 15 }} />
                      ) : (
                        <CheckCircle2 aria-hidden="true" style={{ color: "var(--accent)", width: 15, height: 15 }} />
                      )}
                      <span>{t(sla.messageVi, sla.messageEn)}</span>
                    </div>
                  </div>
                )}
                <label htmlFor="reason">
                  {t(
                    "Nhận xét bắt buộc khi trả sửa hoặc từ chối",
                    "Give a reason for changes or rejection",
                  )}
                </label>
                <textarea
                  id="reason"
                  value={comment}
                  maxLength={600}
                  onChange={(e) => write(e.target.value)}
                />
                <label className="task">
                  <input
                    type="checkbox"
                    checked={confirmed}
                    disabled={sla.blocked}
                    onChange={(e) => confirm(e.target.checked)}
                  />
                  {t(
                    "Đã kiểm tra độc lập nội dung và bằng chứng (Maker != Checker)",
                    "I independently checked the text and evidence (Maker != Checker)",
                  )}{" "}
                  · V{versions.length}
                </label>
                <div className="decisions">
                  <button
                    className="button"
                    disabled={!confirmed || sla.blocked}
                    onClick={() => decide("approved")}
                  >
                    {sla.blocked
                      ? t("Khóa duyệt (SLA 409)", "Blocked (SLA 409)")
                      : t("Duyệt nội dung", "Approve content")}
                  </button>
                  <button
                    disabled={!comment.trim()}
                    onClick={() => decide("changes")}
                  >
                    {t("Yêu cầu sửa", "Request changes")}
                  </button>
                  <button
                    className="reject"
                    disabled={!comment.trim()}
                    onClick={() => decide("rejected")}
                  >
                    {t("Từ chối", "Reject")}
                  </button>
                </div>
              </>
            ) : (
              <p>
                {status === "pending"
                  ? t(
                      "Đã khóa văn bản. Chuyển sang Kiểm soát · 02 để xem xét.",
                      "Text locked. Switch to Checker · 02 for review.",
                    )
                  : t("Không có phiên bản chờ xử lý.", "No pending revision.")}
              </p>
            )}
          </aside>
        </div>
      )}
      <p className="draft-info">
        {t(
          "Mô phỏng trong trình duyệt. Duyệt nội dung không cấp tín dụng hoặc gửi cho khách hàng. Tải lại trang sẽ xóa lịch sử.",
          "Browser simulation. Content approval does not approve credit or deliver advice. Reloading clears history.",
        )}
      </p>
    </div>
  );
}
