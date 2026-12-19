import { useState } from "react";
import { ShieldCheck, History, LockKeyhole } from "lucide-react";
import { useCopy } from "../../lib/language";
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
};

export function Review({ id, state, save, draft, back, toggleConsent }: Props) {
  const t = useCopy(),
    s = samples[id];
  const [actor, switchActor] = useState("rm");
  const [confirmed, confirm] = useState(false);
  const [comment, write] = useState("");
  const { versions, consent } = state;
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
      (action === "approved" ? !confirmed : !comment.trim())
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
          <h2>
            <ShieldCheck />
            {t("Quyền sử dụng dữ liệu", "Data consent")}
          </h2>
          <p>
            {t(
              "Cho phép nhóm tư vấn dùng dữ liệu mẫu của hồ sơ này để lập và kiểm tra tư vấn. Rút quyền sẽ khóa phiên bản đang chờ hoặc đã duyệt. Cấp lại cần gửi phiên bản mới.",
              "Allow the team to prepare and review advice for this sample case. Withdrawal locks pending or approved content. A new submission is needed after a new grant.",
            )}
          </p>
          <button className="button" onClick={() => { if (!consent || window.confirm(t("Rút quyền sẽ khóa tư vấn và xóa bản nháp cùng chứng từ mẫu. Tiếp tục?", "Withdrawal locks advice and clears the draft and sample documents. Continue?"))) toggleConsent(); }}>
            {consent
              ? t("Rút đồng ý", "Withdraw consent")
              : t("Đồng ý sử dụng dữ liệu", "Grant consent")}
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
                  {t("Lịch sử phiên bản", "Revision history")}
                </h3>
                {versions.map((v, i) => (
                  <details key={i}>
                    <summary>
                      V{i + 1} · {labels[v.status]} · {v.submitted}
                    </summary>
                    <small>RM 01 → {roles.checker}</small>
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
                    [consent, t("Đồng ý sử dụng dữ liệu", "Data consent")],
                    [
                      complete,
                      t(
                        "Hoàn tất danh sách trong hồ sơ",
                        "Case checklist complete",
                      ),
                    ],
                    [!!text.trim(), t("Có nội dung tư vấn", "Draft provided")],
                    [
                      !s.repaymentBlocked,
                      t(
                        "Không còn vướng mắc nguồn trả trong mẫu",
                        "No sample repayment block",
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
                    onChange={(e) => confirm(e.target.checked)}
                  />
                  {t(
                    "Đã kiểm tra độc lập nội dung và bằng chứng",
                    "I independently checked the text and evidence",
                  )}{" "}
                  · V{versions.length}
                </label>
                <div className="decisions">
                  <button
                    className="button"
                    disabled={!confirmed}
                    onClick={() => decide("approved")}
                  >
                    {t("Duyệt nội dung", "Approve content")}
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
