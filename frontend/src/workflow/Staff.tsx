import { mayRelease } from "./contract";
import { checkSlaLock } from "../features/demo/mockAdapter";
import { TASK_GUIDANCE } from "./taskGuidance";
import { useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Check,
  CheckCircle2,
  CircleCheck,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";
import { useMoney } from "../lib/money";
import { useCopy } from "../lib/language";
import { Release } from "./OwnerPanel";
import type { PanelProps } from "./Workspace";

export function Staff({
  s,
  send,
  actor,
  requirement,
  independentRm = false,
  onGoToChecks,
  onSwitchRole,
}: PanelProps) {
  const t = useCopy();
  const { short } = useMoney();
  const f = s.staff;
  const [candidate, pick] = useState(f?.selected);
  const [reason, explain] = useState("");
  const [reviewDate, setReviewDate] = useState("2026-12-03");
  const [verified, verify] = useState(false);
  const [comment, write] = useState("");
  const [evidence, record] = useState("");
  const [confirmedDate, setConfirmedDate] = useState("");
  const named = s.caseId === "SME1091";
  const guidance = TASK_GUIDANCE[s.caseId];
  const isCheckerRole = actor.role === "credit_checker";
  const hasDecision = ["APPROVED", "CHANGES_REQUESTED", "REJECTED"].includes(s.status);
  useEffect(() => {
    if (!isCheckerRole || !hasDecision) return;
    requestAnimationFrame(() => {
      document.querySelector(".wf-result-banner")?.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  }, [isCheckerRole, hasDecision, s.status, s.reviewVersion, s.caseId]);
  if (!f) return null;

  const checker = actor.role === "credit_checker";
  const editable = !checker && ["DRAFT", "CHANGES_REQUESTED"].includes(s.status);
  const pending = checker && s.status === "PENDING_REVIEW";
  const dirty = candidate !== f.selected;
  const choice = f.plans.find((p) => p.id === f.selected);
  const suggested = f.plans.find((p) => p.id === f.preferred);
  const sla = checkSlaLock(s.caseId, reviewDate || "2026-12-03", choice?.days);
  // Keep the sample review form consistent with the December window in portfolio.ts.
  const monthMismatch = sla.applicable && !!reviewDate && !/^2026-12-\d{2}$/.test(reviewDate);
  const dateLock = !reviewDate
    ? t("Chọn ngày kiểm tra.", "Choose a review date.")
    : monthMismatch
      ? t("Hồ sơ mẫu chỉ nhận ngày kiểm tra trong tháng 12/2026.", "This sample requires a review date in December 2026.")
      : sla.blocked ? t(sla.messageVi, sla.messageEn) : null;
  const scored = f.plans.some((p) => p.score !== null);
  const columns = [
    t("Phương án", "Product"),
    t("Hạn mức", "Limit"),
    t("Lãi / năm", "Rate / year"),
    t("Giải ngân", "Payout"),
    t("Điểm", "Score"),
  ].slice(0, scored ? 5 : 4);

  const focusField = (elId: string) => {
    const el = document.getElementById(elId);
    if (el) {
      el.scrollIntoView({ block: "center" });
      el.focus();
    }
  };

  if (checker && s.status === "DRAFT") {
    return (
      <div className="wf-inline" role="status">
        <ShieldCheck aria-hidden="true" />
        <span>
          {t(
            "Chưa có bản trình duyệt. RM cần hoàn tất xác minh và gửi trước.",
            "Waiting for the RM to verify and submit.",
          )}
        </span>
        {onSwitchRole && (
          <button type="button" onClick={() => onSwitchRole("rm")}>
            {t("Quay lại RM", "Return to RM")}
          </button>
        )}
      </div>
    );
  }

  // Checker side-by-side comparison block (Rules Engine vs RM selection vs override/evidence)
  const renderCheckerDiff = () => (
    <section className="wf-box wf-compare-wrap" aria-label={t("So sánh bản trình duyệt", "Submission comparison")}>
      <div className="wf-cap">
        <ShieldCheck size={20} aria-hidden="true" />
        {t("Đối chiếu bản trình", "Side-by-side Checker comparison")} · v{s.reviewVersion ?? s.version}
      </div>
      <div className="wf-compare-grid">
        <div className="wf-compare-col">
          <small className="cc-mono">{t("Rules Engine đề xuất", "Rules Engine pick")}</small>
          <h3>{suggested?.label ?? t("Không đề xuất vay", "Non-credit plan")}</h3>
          {suggested ? (
            <p>
              {short(suggested.limitVnd)} ·{" "}
              {suggested.ratePct === null ? "—" : `${suggested.ratePct.toLocaleString(t("vi-VN", "en-US"))}%`} ·{" "}
              {suggested.days} {t("ngày", "days")}
            </p>
          ) : (
            <p>{t("Chi phí vận hành vượt lợi nhuận gộp (R-19).", "Structural block R-19")}</p>
          )}
        </div>
        <div className="wf-compare-col" data-changed={Boolean(f.override)}>
          <small className="cc-mono">{t("RM lựa chọn", "RM selection")}</small>
          <h3>{choice?.label ?? t("Không đề xuất vay", "Non-credit plan")}</h3>
          {choice ? (
            <p>
              {short(choice.limitVnd)} ·{" "}
              {choice.ratePct === null ? "—" : `${choice.ratePct.toLocaleString(t("vi-VN", "en-US"))}%`} ·{" "}
              {choice.days} {t("ngày", "days")}
              {f.coveragePct?.[choice.id] !== undefined
                ? ` · ${f.coveragePct[choice.id].toLocaleString(t("vi-VN", "en-US"))}%`
                : ""}
            </p>
          ) : (
            <p>{t("Giữ nguyên phương án không vay", "Maintained non-credit advice")}</p>
          )}
        </div>
        <div className="wf-compare-col">
          <small className="cc-mono">{t("Lý do và chứng từ", "Override reason / Evidence")}</small>
          <p>{f.override || t("Giữ nguyên đề xuất của Rules Engine.", "Kept the Rules Engine pick.")}</p>
          <small>{t("RM xác minh", "RM recorded evidence")}: {f.evidence || t("—", "—")}</small>
        </div>
      </div>
    </section>
  );

  // Durable decision banner after Checker acts (never just a transient toast)
  const renderDecisionOutcome = () => {
    if (!["APPROVED", "CHANGES_REQUESTED", "REJECTED"].includes(s.status)) return null;
    const isApp = s.status === "APPROVED";
    const isChg = s.status === "CHANGES_REQUESTED";
    const Icon = isApp ? CheckCircle2 : isChg ? AlertCircle : XCircle;
    const toneClass = isApp ? "wf-result-ok" : isChg ? "wf-result-warn" : "wf-result-red";
    return (
      <div className={`wf-result-banner ${toneClass}`} role="status">
        <Icon aria-hidden="true" />
        <div>
          <strong>
            {isApp
              ? t("Đã phê duyệt nội dung tư vấn", "Advisory content approved")
              : isChg
                ? t("Đã yêu cầu bổ sung (trả về RM)", "Changes requested (returned to RM)")
                : t("Đã từ chối bản trình duyệt", "Submission rejected")}
            {" · "}v{s.reviewVersion ?? s.version}
          </strong>
          <p>
            {isApp
              ? t(
                  "Đã duyệt nội dung tư vấn. Ngân hàng chưa quyết định cấp tín dụng.",
                  "The advice has been approved. The bank has not made a lending decision.",
                )
              : isChg
                ? t("Nhận xét Checker: ", "Checker feedback: ") + (f.comment || "—")
                : t("Lý do từ chối: ", "Rejection reason: ") + (f.comment || "—")}
          </p>
        </div>
      </div>
    );
  };

  // Explicit lock explanation for RM submit button
  const submitLockReason = dirty
    ? t("Hãy bấm Cập nhật phương án hoặc Hủy thay đổi trước.", "Save or cancel your product change first.")
    : f.blockers.length > 0
      ? guidance
        ? t(guidance.missingHintVi, guidance.missingHintEn)
        : f.blockers[0]
      : requirement
        ? t("Cần hoàn tất việc sau. ", "Incomplete checklist items: ") + requirement
        : !mayRelease(s.advice)
          ? t("Phương án này chưa được phép phát hành. Xem lại các lựa chọn trong bảng xếp hạng.", "Release permission is unavailable for this option.")
          : !verified
            ? t("Đối chiếu dữ liệu và nội dung gửi SME rồi đánh dấu xác nhận.", "Check the verification box before submitting.")
            : null;

  const jumpToMissing = () => {
    if (requirement) {
      onGoToChecks?.();
      const checks = document.getElementById("case-checks");
      const field = checks?.querySelector<HTMLElement>('input[type="checkbox"]:not(:checked):enabled, textarea:enabled');
      field?.focus();
    } else if (!mayRelease(s.advice)) {
      document.querySelector<HTMLInputElement>('.wf-rank input[name="plan"]:checked')?.focus();
    } else {
      focusField("rm-verify-check");
    }
  };

  const sme1338ApproveLock =
    s.caseId === "SME1338"
      ? t(
          "Khóa duyệt phát hành (A10): còn thiếu 320.744.564 đ nguồn trả chưa xác minh — Checker chỉ có thể Yêu cầu chỉnh sửa hoặc Từ chối.",
          "Release approval locked (A10): VND 320,744,564 repayment gap unverified — Checker may only Request changes or Reject.",
        )
      : null;
  const checkerApproveLock = dateLock ?? sme1338ApproveLock ?? (!mayRelease(s.advice)
    ? t("Phương án chưa có quyền phát hành.", "Release permission unavailable.")
    : !verified
      ? t("Cần xác nhận đã kiểm tra độc lập trước khi duyệt.", "Confirm independent check before approving.")
      : null);

  return (
    <>
      {renderDecisionOutcome()}
      {checker && renderCheckerDiff()}

      <div className="wf-grid">
        <div>
          <section className="wf-box wf-rank" data-scored={scored}>
            <div className="wf-title">
              <h2>
                {s.caseId === "SME0007"
                  ? t("Phương án không vay", "Non-credit plan")
                  : t("Xếp hạng gói vay", "Product ranking")}
              </h2>
              {f.needVnd !== undefined && (
                <span>
                  {t("Nhu cầu", "Need")}{" "}
                  <b>
                    {short(f.needVnd)}
                    {f.needVnd >= 1000000 ? " VND" : ""}
                  </b>
                </span>
              )}
            </div>
            {f.plans.length > 0 && (
              <p>
                {t(
                  "Thứ tự do Rules Engine xác định. Thanh màu thể hiện tỷ lệ đáp ứng.",
                  "Ordered by the rules engine. Bars show funding coverage.",
                )}
              </p>
            )}
            {f.plans.length ? (
              <div role="group" aria-label={columns[0]}>
                <div className="wf-row wf-labels" aria-hidden="true">
                  {columns.map((x) => (
                    <span key={x}>{x}</span>
                  ))}
                </div>
                {f.plans.map((p, i) => {
                  const selected = p.id === candidate;
                  const values = [
                    short(p.limitVnd),
                    p.ratePct === null
                      ? "—"
                      : p.ratePct.toLocaleString(t("vi-VN", "en-US")) + "%",
                    p.days + t(" ngày", " days"),
                    p.score ?? "—",
                  ];
                  return (
                    <label key={p.id} className="wf-row wf-product" data-active={selected}>
                      <span className="wf-name">
                        {editable && f.preferred ? (
                          <input
                            type="radio"
                            name="plan"
                            aria-label={p.label}
                            checked={selected}
                            onChange={() => {
                              pick(p.id);
                              explain("");
                              verify(false);
                            }}
                          />
                        ) : selected ? (
                          <CircleCheck size={17} />
                        ) : null}
                        <span>
                          <b>
                            {i + 1}. {p.label}
                          </b>
                          {p.id === f.preferred && (
                            <small>{t("Hệ thống đề xuất", "Engine pick")}</small>
                          )}
                          {p.id === f.selected && p.id !== f.preferred && (
                            <small>{t("RM đã chọn", "RM selection")}</small>
                          )}
                        </span>
                      </span>
                      {values.slice(0, columns.length - 1).map((value, j) => (
                        <span key={columns[j + 1]}>
                          <small>{columns[j + 1]}</small>
                          {value}
                          {j === 0 && f.coveragePct?.[p.id] !== undefined && (
                            <span className="wf-cover">
                              <i>
                                <i style={{ width: f.coveragePct[p.id] + "%" }} />
                              </i>
                              {f.coveragePct[p.id].toLocaleString(t("vi-VN", "en-US"))}%
                            </span>
                          )}
                        </span>
                      ))}
                    </label>
                  );
                })}
              </div>
            ) : (
              <p className="wf-inline">
                {t("Không có gói vay để lựa chọn.", "No loan options to select.")}
              </p>
            )}
            {dirty && candidate && (
              <div className="wf-change">
                <p>{f.plans.find((p) => p.id === candidate)?.reason}</p>
                {candidate !== f.preferred && (
                  <label htmlFor="rm-override-reason">
                    {t("Lý do đổi gói (bắt buộc)", "Reason for changing product (required)")}
                    <textarea
                      id="rm-override-reason"
                      maxLength={600}
                      value={reason}
                      onChange={(e) => explain(e.target.value)}
                    />
                  </label>
                )}
                <button
                  type="button"
                  className="wf-primary"
                  disabled={candidate !== f.preferred && !reason.trim()}
                  onClick={() => send({ type: "SELECT", id: candidate, reason })}
                >
                  {t("Cập nhật phương án", "Update selection")}
                </button>
                <button type="button" onClick={() => pick(f.selected)}>
                  {t("Hủy", "Cancel")}
                </button>
              </div>
            )}
            {f.excluded.length > 0 && (
              <details>
                <summary>
                  {t("Gói bị loại", "Excluded products")} ({f.excluded.length})
                </summary>
                {f.excluded.map((p) => (
                  <p key={p.id}>
                    <b>{p.id}</b> · {p.reason}
                  </p>
                ))}
              </details>
            )}
          </section>

          <section className="wf-box wf-ai">
            <div className="wf-cap">
              <Sparkles size={19} aria-hidden="true" />
              {t("AI giải thích", "AI explanation")}
            </div>
            {dirty ? (
              <p>
                {t(
                  "Cập nhật phương án để nhận giải thích mới.",
                  "Update the selection to refresh the explanation.",
                )}
              </p>
            ) : s.advice ? (
              <>
                <h2>{choice?.label ?? t("Quản trị dòng tiền", "Cash management")}</h2>
                <p>{s.advice.text}</p>
                <small>
                  {t("Mã tham chiếu", "Reference")} · {s.advice.traceId}
                </small>
              </>
            ) : (
              <p>
                {t(
                  "Đang chờ giải thích cho phương án đã chọn.",
                  "Waiting for an explanation for this selection.",
                )}
              </p>
            )}
          </section>

          {guidance && (
            <details className="wf-box wf-guide-box" open={editable && !!f.blockers.length}>
              <summary className="wf-guide-sum">
                {t("Cách xác minh và chứng từ cần đối chiếu", "Verification and evidence")}
              </summary>
              <dl className="wf-guide-dl">
                <div><dt>{t("Việc cần làm", "Task")}</dt><dd>{t(guidance.taskVi, guidance.taskEn)}</dd></div>
                <div><dt>{t("Lý do", "Why")}</dt><dd>{t(guidance.whyVi, guidance.whyEn)}</dd></div>
                <div><dt>{t("Chứng từ đối chiếu", "Evidence")}</dt><dd>{t(guidance.evidenceVi, guidance.evidenceEn)}</dd></div>
                <div><dt>{t("Thao tác RM", "RM action")}</dt><dd>{t(guidance.actionVi, guidance.actionEn)}</dd></div>
                <div><dt>{t("Lựa chọn hợp lệ", "Valid choices")}</dt><dd>{t(guidance.validChoicesVi, guidance.validChoicesEn)}</dd></div>
                <div><dt>{t("Kết quả dự kiến", "Expected outcome")}</dt><dd>{t(guidance.outcomeVi, guidance.outcomeEn)}</dd></div>
                <div><dt>{t("Điều kiện cần kiểm tra", "Conditions to check")}</dt><dd>{t(guidance.missingHintVi, guidance.missingHintEn)}</dd></div>
              </dl>
            </details>
          )}
        </div>

        <section className="wf-box wf-review">
          <div className="wf-cap">
            <ShieldCheck size={20} aria-hidden="true" />
            {checker
              ? t("Kiểm duyệt độc lập", "Independent review")
              : t("Xác minh & việc cần xử lý", "Verification & open tasks")}
          </div>

          {checker && (
            <p>
              {t("Người trình", "Submitted by")} · {f.maker} · v{s.reviewVersion ?? s.version}
            </p>
          )}
          {checker && hasDecision && (
            <div
              className={`wf-result-banner ${s.status === "APPROVED" ? "wf-result-ok" : s.status === "CHANGES_REQUESTED" ? "wf-result-warn" : "wf-result-red"}`}
              role="status"
              style={{ marginBottom: 12 }}
            >
              <div>
                <strong>
                  {s.status === "APPROVED"
                    ? t("Đã phê duyệt nội dung tư vấn", "Advisory content approved")
                    : s.status === "CHANGES_REQUESTED"
                      ? t("Đã yêu cầu bổ sung (trả về RM)", "Changes requested (returned to RM)")
                      : t("Đã từ chối bản trình duyệt", "Submission rejected")}
                  {" · "}v{s.reviewVersion ?? s.version}
                </strong>
                {f.comment && <p style={{ margin: "4px 0 0" }}>{f.comment}</p>}
              </div>
            </div>
          )}
          {f.comment && (
            <p className="wf-warn">
              {t("Ý kiến Checker", "Checker feedback")} · {f.comment}
            </p>
          )}

          {/* Incomplete checklist surfaced up front for RM */}
          {editable && requirement && (
            <div className="wf-warn wf-task-alert">
              <AlertCircle size={17} aria-hidden="true" />
              <div>
                <strong>{t("Việc chưa hoàn tất", "Incomplete tasks")}</strong>
                <p>{requirement}</p>
                <a
                  className="wf-jump"
                  href="#case-checks"
                  onClick={(e) => {
                    e.preventDefault();
                    if (onGoToChecks) onGoToChecks();
                    else focusField("case-checks");
                  }}
                >
                  {t("Xem các mục chưa hoàn tất", "→ Go to case checklist")}
                </a>
              </div>
            </div>
          )}

          {dirty ? (
            <p>
              {t(
                "Hoàn tất lựa chọn trước khi xác minh.",
                "Finish your selection before verification.",
              )}
            </p>
          ) : (
            <>
              {f.override && (
                <div className="wf-warn">
                  <b>
                    {suggested?.label} → {choice?.label}
                  </b>
                  <p>{f.override}</p>
                </div>
              )}
              {f.evidence && (
                <p>
                  {t("Căn cứ bổ sung", "Evidence")} · {f.evidence}
                </p>
              )}

              {editable && !!f.blockers.length ? (
                <div className="wf-warn">
                  <AlertCircle size={18} aria-hidden="true" />
                  {f.blockers.map((x) => (
                    <p key={x}>{x}</p>
                  ))}
                  {named && (
                    <label htmlFor="rm-date-1091">
                      {t(
                        "Ngày bên mua xác nhận AR-SME1091-0061 (11/02/2027)",
                        "Buyer-confirmed date AR-SME1091-0061 (2027-02-11)",
                      )}
                      <input
                        id="rm-date-1091"
                        type="date"
                        value={confirmedDate}
                        style={{ width: "100%", height: 42 }}
                        onChange={(e) => setConfirmedDate(e.target.value)}
                      />
                    </label>
                  )}
                  <label htmlFor="rm-evidence">
                    {t("Căn cứ xác minh bổ sung (tối thiểu 5 ký tự)", "Additional evidence (min 5 chars)")}
                    <textarea
                      id="rm-evidence"
                      value={evidence}
                      maxLength={600}
                      onChange={(e) => record(e.target.value)}
                    />
                  </label>
                  <button
                    type="button"
                    disabled={
                      !evidence.trim() ||
                      (named && (confirmedDate !== "2027-02-11" || evidence.trim().length < 5))
                    }
                    onClick={() =>
                      send({
                        type: "RECHECK",
                        evidence: named
                          ? "AR-SME1091-0061|" + confirmedDate + "|" + evidence.trim()
                          : evidence,
                      })
                    }
                  >
                    {f.fixedBlock
                      ? t("Ghi nhận căn cứ", "Record evidence")
                      : t("Gửi đánh giá lại", "Request reassessment")}
                  </button>
                  {f.fixedBlock && (
                    <p className="wf-lock-note">
                      {t(
                        "Đang khóa: bản mẫu chỉ ghi nhận căn cứ cục bộ. Cần kết quả đánh giá lại từ hệ thống trước khi gửi Checker (không có nút bỏ qua).",
                        "Locked: evidence recorded locally only. A new engine result is required before submission (no bypass available).",
                      )}
                    </p>
                  )}
                  {named && (confirmedDate !== "2027-02-11" || evidence.trim().length < 5) && (
                    <p className="wf-lock-note">
                      {t(
                        "Cần nhập đúng ngày 11/02/2027 và mã tham chiếu tối thiểu 5 ký tự.",
                        "Enter date 2027-02-11 and at least 5 characters of reference.",
                      )}
                    </p>
                  )}
                </div>
              ) : editable ? (
                <>
                  <label className="wf-verify" htmlFor="rm-verify-check">
                    <input
                      id="rm-verify-check"
                      type="checkbox"
                      checked={verified}
                      disabled={!s.advice || !!requirement}
                      onChange={(e) => verify(e.target.checked)}
                    />
                    {t(
                      "Tôi đã đối chiếu dữ liệu, điều kiện và nội dung gửi SME.",
                      "I verified the data, conditions and customer copy.",
                    )}
                  </label>
                  <button
                    type="button"
                    className="wf-primary"
                    disabled={!!requirement || !verified || !mayRelease(s.advice)}
                    onClick={() => send({ type: "SUBMIT", verified: true })}
                  >
                    {t("Gửi Checker", "Submit for review")} <ArrowRight size={16} />
                  </button>
                  {submitLockReason && (
                    <p className="wf-lock-note">
                      {submitLockReason}{" "}
                      <button
                        type="button"
                        className="wf-jump-btn"
                        onClick={jumpToMissing}
                      >
                        {t("Đi tới phần cần kiểm tra", "Jump to field")}
                      </button>
                    </p>
                  )}
                </>
              ) : null}

              {pending &&
                (actor.id === f.maker ? (
                  <p>{t("Cần người kiểm duyệt khác.", "A different reviewer is required.")}</p>
                ) : (
                  <>
                    {sla.applicable && (
                      <div className="wf-warn">
                        <label htmlFor="checker-sla-date">
                          {t("Ngày kiểm tra hạn giải ngân", "Disbursement timing review date")}
                          <input
                            id="checker-sla-date"
                            min="2026-12-01"
                            max="2026-12-31"
                            aria-describedby="checker-date-note"
                            aria-invalid={!!dateLock}
                            type="date"
                            style={{ width: "100%", height: 42, font: "inherit" }}
                            value={reviewDate}
                            onChange={(e) => {
                              setReviewDate(e.target.value);
                              verify(false);
                            }}
                          />
                        </label>
                        <p id="checker-date-note" role="status">
                          {dateLock ?? t(sla.messageVi, sla.messageEn)}
                        </p>
                      </div>
                    )}
                    <label className="wf-verify" htmlFor="checker-verify">
                      <input
                        id="checker-verify"
                        type="checkbox"
                        checked={verified}
                        disabled={!!dateLock}
                        onChange={(e) => verify(e.target.checked)}
                      />
                      {t(
                        "Đã kiểm tra độc lập phiên bản này",
                        "I verified this version independently",
                      )}
                    </label>
                    <label htmlFor="checker-comment">
                      {t(
                        "Nhận xét bắt buộc khi trả lại hoặc từ chối",
                        "Feedback required for revision or rejection",
                      )}
                      <textarea
                        id="checker-comment"
                        value={comment}
                        maxLength={600}
                        onChange={(e) => write(e.target.value)}
                      />
                    </label>
                    <button
                      type="button"
                      disabled={!!checkerApproveLock}
                      className="wf-primary"
                      onClick={() => send({ type: "APPROVE", comment, reviewDate })}
                    >
                      <Check size={17} />
                      {t("Duyệt và phát hành", "Approve and release")}
                    </button>
                    {checkerApproveLock && (
                      <p className="wf-lock-note">
                        {checkerApproveLock}{" "}
                        {dateLock ? (
                          <button type="button" className="wf-jump-btn" onClick={() => focusField("checker-sla-date")}>
                            {t("Sửa ngày", "Edit date")}
                          </button>
                        ) : !sme1338ApproveLock && !verified && (
                          <button
                            type="button"
                            className="wf-jump-btn"
                            onClick={() => focusField("checker-verify")}
                          >
                            {t("Đi tới ô xác nhận", "Jump to checkbox")}
                          </button>
                        )}
                      </p>
                    )}
                    <button
                      type="button"
                      disabled={!comment.trim()}
                      onClick={() => send({ type: "REQUEST_CHANGES", comment })}
                    >
                      {t("Trả chỉnh sửa", "Request changes")}
                    </button>
                    <button
                      type="button"
                      className="wf-link"
                      disabled={!comment.trim()}
                      onClick={() => send({ type: "REJECT", comment })}
                    >
                      {t("Từ chối", "Reject")}
                    </button>
                    {!comment.trim() && (
                      <p className="wf-lock-note">
                        {t(
                          "Nhập nhận xét ở ô trên để bật Trả chỉnh sửa / Từ chối.",
                          "Enter feedback above to enable Request changes / Reject.",
                        )}
                      </p>
                    )}
                  </>
                ))}

              {s.advice && (
                <div className="wf-preview-block">
                  <h3>
                    {independentRm
                      ? t(
                          "Nội dung dự kiến gửi SME",
                          "RM preview (RM session only)",
                        )
                      : t("Nội dung gửi SME", "SME preview")}
                  </h3>
                  {independentRm && (
                    <small className="wf-preview-sub">
                      {t(
                        "Không thay đổi kết quả ở tour SME độc lập.",
                        "Does not modify the independent SME tour.",
                      )}
                    </small>
                  )}
                  <Release advice={s.advice} />
                </div>
              )}
              {s.advice && !mayRelease(s.advice) && (
                <p className="wf-warn">
                  {t(
                    "Chưa có quyền phát hành cho phương án này.",
                    "Release permission is unavailable for this selection.",
                  )}
                </p>
              )}
            </>
          )}
        </section>
      </div>
    </>
  );
}
