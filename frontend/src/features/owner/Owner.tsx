import { useEffect, useRef, useState } from "react";
import {
  ShieldCheck,
  LockKeyhole,
  ArrowRight,
  FileText,
  ChartNoAxesCombined,
  SlidersHorizontal,
  RotateCcw,
} from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import type { GranularConsent } from "../advice/Advice";
import type { VerifiedAdviceRecord } from "../demo/verifiedAdvice";
import { examples } from "../simulation/examples";
import { series } from "../landing/sample";
import { CashChart } from "../forecast/CashChart";
import { Comparison } from "../simulation/Comparison";
import { snapshots } from "../simulation/publicData";
import { samples } from "../advice/samples";
import "./Mobile.css";

const buffers = {
  SME0009: 345848000,
  SME1091: 877044000,
  SME0007: 271922000,
  SME1338: 30000000,
};

type TabId = "cash" | "try" | "files" | "report";

type Props = {
  demoTab?: string;
  controlledTab?: TabId;
  onTabChange?: (tab: TabId) => void;
  tourStep?: number;
  demoDelay?: number;
  onDelay?: (delay: number) => void;
  simExtra?: number;
  onExtraChange?: (extra: number) => void;
  simExtended?: boolean;
  onExtendedChange?: (ext: boolean) => void;
  onInteract?: () => void;
  id: string;
  consent: boolean;
  granularConsent?: GranularConsent;
  onToggleGranular?: (key: keyof GranularConsent) => void;
  sent: string[];
  mark: (files: string[]) => void;
  locked: boolean;
  toggleConsent: () => void;
  independentMode?: boolean;
  verifiedAdvice?: VerifiedAdviceRecord | null;
  requested?: boolean;
  onRequestLoan?: () => boolean;
  onResetSme?: () => void;
  sessionGen?: number;
  report?: {
    text: string;
    version: number;
    when?: string;
    conditional?: boolean;
    requested: boolean;
    request?: () => Promise<unknown>;
  };
};

export function Owner({
  id,
  demoTab,
  controlledTab,
  onTabChange,
  tourStep,
  demoDelay,
  onDelay,
  simExtra,
  onExtraChange,
  simExtended,
  onExtendedChange,
  onInteract,
  consent,
  granularConsent,
  onToggleGranular,
  toggleConsent,
  independentMode = false,
  verifiedAdvice,
  requested = false,
  onRequestLoan,
  onResetSme,
  sessionGen,
  report,
  sent,
  mark,
  locked,
}: Props) {
  const g: GranularConsent = granularConsent ?? {
    customer_data: consent,
    cic_app_c1: consent,
    cic_legal_c2: false,
  };
  const t = useCopy();
  const { short, amount } = useMoney();
  const embedded = controlledTab !== undefined || demoTab !== undefined;
  const query = new URLSearchParams(location.hash.split("?")[1]);
  const [sending, setSending] = useState(false);
  const [requestError, setRequestError] = useState(false);
  const [deferred, setDeferred] = useState(false);
  const [planReviewed, setPlanReviewed] = useState(false);
  const [localActive, setLocalActive] = useState(demoTab);
  const content = useRef<HTMLDivElement>(null);

  // Native <dialog> confirmation for independent SME demo (no window.confirm, autofocus Cancel)
  const confirmDialogRef = useRef<HTMLDialogElement>(null);
  const [dialogAction, setDialogAction] = useState<
    | null
    | { kind: "withdraw-all" }
    | { kind: "withdraw-key"; key: "customer_data" | "cic_app_c1" }
    | { kind: "request-loan" }
  >(null);

  // Close pending dialog if consent is lost or SME session is reset
  useEffect(() => {
    if (confirmDialogRef.current?.open) {
      confirmDialogRef.current.close();
      setDialogAction(null);
    }
  }, [sessionGen]);

  useEffect(() => {
    if (!consent && dialogAction?.kind === "request-loan" && confirmDialogRef.current?.open) {
      confirmDialogRef.current.close();
      setDialogAction(null);
    }
  }, [consent, dialogAction]);

  const openConfirm = (
    action: NonNullable<typeof dialogAction>,
  ) => {
    onInteract?.();
    setDialogAction(action);
    queueMicrotask(() => confirmDialogRef.current?.showModal());
  };

  const [localExtra, setLocalExtra] = useState(() => {
    const n = Number(query.get("extra"));
    return !embedded && n >= 0 && n <= 1000 && n % 10 === 0 ? n : 0;
  });
  const extra = simExtra !== undefined ? simExtra : localExtra;

  const [localDelay, changeDelay] = useState(() =>
    embedded ? demoDelay ?? 0 : Number(query.get("delay")),
  );
  const requestedDelay = onDelay && demoDelay !== undefined ? demoDelay : localDelay;
  const delay =
    id === "SME1091" && [1, 2, 4, 5].includes(requestedDelay) ? requestedDelay : 0;

  const [localExtended, setLocalExtended] = useState(
    () =>
      id === "SME1338" &&
      (embedded ? (controlledTab ?? demoTab) === "try" : query.get("extension") === "15"),
  );
  const extended = simExtended !== undefined ? simExtended : localExtended;

  function route(section: string, days = delay, funds = extra, later = extended) {
    const params = new URLSearchParams({ tab: section });
    if (later) params.set("extension", "15");
    if (days) params.set("delay", String(days));
    if (funds) params.set("extra", String(funds));
    return (location.hash.startsWith("#/linked/") ? "#/linked/owner/" : "#/owner/") + id + "?" + params;
  }

  function simulate(days: number, funds: number, later = extended) {
    onInteract?.();
    if (onExtendedChange) onExtendedChange(later);
    else setLocalExtended(later);
    if (days !== delay) onDelay?.(days);
    if (!onDelay || demoDelay === undefined) changeDelay(days);
    if (onExtraChange) onExtraChange(funds);
    else setLocalExtra(funds);
    if (!embedded) history.replaceState(null, "", route("try", days, funds, later));
  }

  function backToTop() {
    if (embedded && content.current) content.current.scrollTop = 0;
    else window.scrollTo(0, 0);
  }

  function open(section: TabId) {
    onInteract?.();
    if (onTabChange) onTabChange(section);
    else if (embedded) setLocalActive(section);
    else location.hash = route(section);
    backToTop();
  }

  const key = id as keyof typeof series;
  const s = samples[id];
  const base = series[key];
  const buffer = buffers[key];
  const first = base.findIndex((n) => n < 0) + 1;
  const low = Math.min(...base);
  const documents = s.items.filter((i) => i[1] === "SME" && !i[3]);
  const next = (delay ? snapshots[delay].balances : base).map(
    // AP-SME1338-0037 moves from week 1 to week 3 (5 to 20 December).
    (v, week) =>
      v + extra * 1e6 + (extended && week < 2 ? examples.SME1338.bill_id[0].amount : 0),
  );
  const need = Math.max(
    0,
    Math.ceil((buffer - Math.min(...next)) / 1e6) * 1e6,
  );
  const sections: { id: TabId; label: string; Icon: typeof ChartNoAxesCombined }[] = [
    { id: "cash", label: t("Dòng tiền", "Cash flow"), Icon: ChartNoAxesCombined },
    { id: "try", label: t("Kịch bản", "What-if"), Icon: SlidersHorizontal },
    { id: "files", label: t("Hồ sơ", "Files"), Icon: ShieldCheck },
    { id: "report", label: t("Tư vấn", "Advice"), Icon: FileText },
  ];
  const activeId = controlledTab ?? (embedded ? localActive : query.get("tab"));
  const current = sections.find(({ id: sid }) => sid === activeId) ?? sections[0];
  const tab = current.id;
  useEffect(() => {
    if (content.current) content.current.scrollTop = 0;
    if (embedded && window.matchMedia("(max-width: 767px)").matches) window.scrollTo(0, 0);
  }, [id, tab, tourStep, embedded]);

  const Root = embedded ? "section" : "main";
  const Title = embedded ? "h2" : "h1";
  const trough = base.indexOf(low) + 1;
  const firstNext = next.findIndex((n) => n < 0) + 1;
  const delta = need - s.need;

  const missingConsentKeys = (["customer_data", "cic_app_c1"] as const).filter(
    (k) => !g[k],
  );

  function consentAction() {
    onInteract?.();
    if (consent) {
      openConfirm({ kind: "withdraw-all" });
      return;
    }
    toggleConsent();
  }

  function toggleOneKey(k: "customer_data" | "cic_app_c1") {
    onInteract?.();
    if (g[k] && consent && independentMode) {
      openConfirm({ kind: "withdraw-key", key: k });
      return;
    }
    if (onToggleGranular) onToggleGranular(k);
    else consentAction();
  }

  const runConfirmedDialogAction = () => {
    const act = dialogAction;
    confirmDialogRef.current?.close();
    setDialogAction(null);
    if (!act) return;
    if (act.kind === "withdraw-all") {
      toggleConsent();
    } else if (act.kind === "withdraw-key") {
      if (onToggleGranular) onToggleGranular(act.key);
      else toggleConsent();
    } else if (act.kind === "request-loan") {
      const ok = onRequestLoan?.() ?? false;
      if (!ok) setRequestError(true);
      else setRequestError(false);
    }
  };

  const stepForTab = tab === "cash" ? 1 : tab === "try" ? 3 : tab === "files" ? 4 : consent ? 5 : 4;
  const naText = t("Không áp dụng", "Not applicable");
  const isApprovedIndependent =
    independentMode && consent && verifiedAdvice?.status === "APPROVED";
  const isBlockedIndependent =
    independentMode && consent && verifiedAdvice?.status === "BLOCKED";

  return (
    <Root className={"owner cc-mobile" + (embedded ? " cc-embedded" : "")}>
      <div className="cc-content" ref={content}>
        <div className="cc-mobile-top">
          <Title>
            {tab === "cash" ? t("Dòng tiền của tôi", "My cash flow") : current.label}
          </Title>
          <div className="cc-mobile-badges">
            <small>{t("Giả lập", "Demo")}</small>
            {!embedded && independentMode && onResetSme && (
              <button
                type="button"
                className="cc-mini-reset"
                onClick={onResetSme}
                aria-label={t("Đặt lại phiên SME", "Reset SME session")}
              >
                <RotateCcw aria-hidden="true" />
              </button>
            )}
          </div>
        </div>

        {tab === "cash" && (
          <>
            <section className="cc-balance">
              <span>
                {t("Âm tiền từ tuần ", "Negative balance from week ")}
                {first || "—"}
              </span>
              <strong title={amount(-low)}>
                {short(-low)}
                {t(" đồng", " VND")}
              </strong>
              <span>
                {t("Mức thiếu cao nhất ở tuần ", "Peak shortfall in week ")}
                {trough}
              </span>
              <div>
                {t("Dưới dự phòng từ tuần", "Below buffer from week")}{" "}
                <b>{base.findIndex((n) => n < buffer) + 1 || "—"}</b>
              </div>
              <div>
                {t("Ngày cần vốn", "Funding date")} <b>{s.due}</b>
              </div>
            </section>

            {tourStep === 2 && (
              <aside className="cc-cause-box" aria-live="polite">
                <strong>{t("Nguyên nhân thiếu hụt", "Cause of shortfall")}</strong>
                <p>{{
                  SME0009: t("Đến hạn trả tiền nhập hàng trước khi thu tiền bán. Số dư dự kiến dương trở lại ở tuần 21.", "Suppliers are paid before sales are collected. Cash is expected to recover in week 21."),
                  SME1091: t("Bạn cần tiền từ tuần 3 nhưng phải chờ đến tuần 11 để thu hóa đơn lớn.", "You need funds in week 3 but expect your large payment in week 11."),
                  SME0007: t("Chi phí vận hành chiếm 25,14% doanh thu, cao hơn mức lãi gộp 15,24%.", "Operating costs at 25.14% of revenue exceed the 15.24% gross margin."),
                  SME1338: t("Tiền hàng phải trả ngày 05/12 nhưng khoản thu kế tiếp dự kiến ngày 28/12 vẫn chưa được xác nhận.", "The bill is due on 5 December. The expected 28 December payment is still unconfirmed."),
                }[key]}</p>
                {id === "SME1091" && <p className="cc-cause-source">{t(...s.source)}</p>}
              </aside>
            )}

            <article className="cc-cash">
              <CashChart
                compact
                points={base.map((so_du_cuoi_vnd, i) => ({
                  tuan: i + 1,
                  so_du_cuoi_vnd,
                }))}
                buffer={buffer}
              />
              <button type="button" className="button cc-next" onClick={() => open("try")}>
                {t("Thử kịch bản", "Try a scenario")} <ArrowRight aria-hidden="true" />
              </button>
              {!embedded && (
                <a className="back cc-tour-link" href={`#/demo/${id}/step/${stepForTab}`}>
                  {independentMode ? t("Mở lại hướng dẫn 6 bước", "Reopen 6-step guide") : t("Sang hướng dẫn SME độc lập", "Switch to independent SME guide")}
                </a>
              )}
              <dl className="cc-summary">
                <div>
                  <dt>{t("Dự phòng", "Safety buffer")}</dt>
                  <dd>{short(buffer)}</dd>
                </div>
                <div>
                  <dt>{t("Nhu cầu gồm dự phòng", "Need including buffer")}</dt>
                  <dd>{short(s.need)}</dd>
                </div>
              </dl>
              <small>
                {t(
                  "Dự báo 26 tuần. Khoản thiếu cộng dự phòng, làm tròn lên triệu đồng. Đây chưa phải số tiền được duyệt vay.",
                  "26-week forecast. Peak deficit plus buffer, rounded to millions of VND. This is not an approved loan.",
                )}
              </small>
              <details>
                <summary>{t("Bảng số dư 26 tuần", "26-week balances")}</summary>
                <div className="scroll" tabIndex={0} role="region" aria-label={t("Bảng số dư 26 tuần", "26-week balances")}>
                  <table>
                    <thead>
                      <tr>
                        <th scope="col">{t("Tuần", "Week")}</th>
                        <th scope="col">{t("Số dư", "Balance")} (VND)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {base.map((n, i) => (
                        <tr key={i}>
                          <th scope="row">{i + 1}</th>
                          <td className={n < 0 ? "loss" : ""}>{amount(n)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
              <small>
                {t("Dữ liệu mẫu ngày 03/12/2026", "Sample data as of 3 Dec 2026")} · {id}
              </small>
            </article>
          </>
        )}

        {tab === "try" && (
          <div className="simulator">
            <section className="owner-input">
              <div className="row">
                <h2>{t("Thử thay đổi", "Assumptions")}</h2>
                <button type="button" onClick={() => simulate(0, 0, false)}>
                  {t("Khôi phục gốc", "Reset")}
                </button>
              </div>
              {id === "SME1338" && (
                <label>
                  {t("Hạn trả nhà cung cấp", "Supplier payment date")}
                  <select
                    name="extension"
                    value={extended ? 15 : 0}
                    onChange={(e) => simulate(0, extra, e.target.value === "15")}
                  >
                    <option value={0}>
                      {t("05/12/2026 · Đúng hạn", "5 Dec 2026 · Original date")}
                    </option>
                    <option value={15}>
                      {t("20/12/2026 · Gia hạn 15 ngày", "20 Dec 2026 · 15 days later")}
                    </option>
                  </select>
                  <small>
                    {t(
                      "Giả định nhà cung cấp đồng ý dời khoản chi 383,94 triệu đồng sang tuần 3 (không coi là đã được đồng ý).",
                      "Assumes the supplier agrees to defer VND 383.94m to week 3 (not yet approved).",
                    )}
                  </small>
                </label>
              )}
              {id === "SME1091" && (
                <label>
                  {t("Thời gian chậm thu", "Receipt delay")}
                  <select
                    name="delay"
                    value={delay}
                    onChange={(e) => simulate(Number(e.target.value), extra)}
                  >
                    <option value={0}>{t("Đúng hạn", "On time")}</option>
                    {[1, 2, 4, 5].map((i) => (
                      <option key={i} value={i}>
                        {i < 3
                          ? t("Một hóa đơn", "One invoice")
                          : t("Tất cả", "All receipts")}{" "}
                        · {(i % 3) * 7} {t("ngày", "days")}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              {id === "SME0007" && (
                <p className="cc-post-loan-note">
                  <strong>{t("Đối chiếu sau vay (dữ liệu mẫu, tách khỏi thanh trượt)", "Post-loan check (sample, separate from slider)")}</strong>
                  <br />
                  {t(
                    "Cuối tuần 26 không vay: −3.076.525.000 đ · Sau vay & hoàn trả: −3.249.727.940 đ.",
                    "Week 26 without loan: −VND 3,076,525,000 · After loan & repayment: −VND 3,249,727,940.",
                  )}
                </p>
              )}
              {delay > 0 && delay < 3 && <small>{t(...s.source)}</small>}
              <label>
                {t("Vốn bổ sung từ tuần 1", "Equity from week 1")} · {amount(extra * 1e6)}
                <input
                  type="range"
                  name="equity"
                  min="0"
                  max="1000"
                  step="10"
                  value={extra}
                  aria-valuetext={amount(extra * 1e6)}
                  onChange={(e) => simulate(delay, Number(e.target.value))}
                />
              </label>
              <small>
                {t(
                  "Vốn thêm chỉ cộng một lần vào số dư đầu kỳ. Tư vấn gốc được giữ nguyên.",
                  "Equity is added once to opening cash. Baseline advice stays unchanged.",
                )}
              </small>
            </section>
            {delay || extra || extended ? (
              <p className="cc-impact" role="status">
                {delay > 0 && delay < 3 && extra === 0 ? (
                  t(
                    "Hóa đơn này đến hạn ở tuần 11, sau đáy tuần 4. Thu chậm kéo dài thời gian âm nhưng mức thiếu cao nhất giữ nguyên.",
                    "The invoice is due in week 11, after the week 4 low. The delay extends the shortfall without changing its peak.",
                  )
                ) : (
                  <>
                    {delta === 0
                      ? t("Nhu cầu giữ nguyên.", "Funding need is unchanged.")
                      : (delta > 0
                          ? t("Cần thêm ", "Additional funding of ")
                          : t("Nhu cầu giảm ", "Funding need falls by ")) +
                        short(Math.abs(delta)) +
                        t(" đồng.", " VND.")}{" "}
                    {firstNext
                      ? t("Số dư âm từ tuần ", "Negative balance from week ") +
                        firstNext +
                        "."
                      : t(
                          "Số dư không âm trong 26 tuần.",
                          "No negative balance over 26 weeks.",
                        )}
                  </>
                )}
              </p>
            ) : null}
            <Comparison
              base={base}
              next={next}
              baseNeed={s.need}
              need={need}
              outside={delay ? snapshots[delay].outside : 0}
            />
          </div>
        )}

        {tab === "files" && (
          <div className="owner-grid">
            <section className="card">
              <div className="row" style={{ flexWrap: "wrap", gap: 6 }}>
                <h2>{t("Quyền dữ liệu", "Data consent")}</h2>
                <span className="cc-chip cc-chip-sme cc-mono">PDPL 91/2025</span>
              </div>
              <p>
                {consent
                  ? t(
                      "Bạn đã cấp đủ cả hai quyền tư vấn. Rút một trong hai quyền sẽ ẩn tư vấn ngay lập tức.",
                      "Both required permissions are granted. Withdrawing either immediately hides advice.",
                    )
                  : missingConsentKeys.length === 1
                    ? t(
                        `Còn thiếu 1 quyền bắt buộc: ${missingConsentKeys[0] === "customer_data" ? "Xử lý dữ liệu dòng tiền" : "Tra cứu thông tin tín dụng (CIC)"}.`,
                        `Missing 1 required permission: ${missingConsentKeys[0] === "customer_data" ? "Cashflow data" : "CIC inquiry (C1)"}.`,
                      )
                    : t(
                        "Bật đủ 2 quyền bắt buộc để xem tư vấn mẫu. Bạn vẫn xem được dòng tiền khi chưa cấp quyền.",
                        "Enable both required permissions to view sample advice. Cash flow stays visible without consent.",
                      )}
              </p>
              <div style={{ display: "grid", gap: 8, marginBlock: 10 }}>
                {(
                  [
                    [
                      "customer_data",
                      t("Xử lý dữ liệu dòng tiền", "Cashflow data"),
                      t("Phân tích thu chi 26 tuần để lập phương án", "Analyze 26-week cash flows"),
                    ],
                    [
                      "cic_app_c1",
                      t("Tra cứu thông tin tín dụng (CIC)", "CIC inquiry (C1)"),
                      t("Kiểm tra điều kiện sản phẩm và nghĩa vụ nợ", "Check product eligibility"),
                    ],
                  ] as const
                ).map(([k, label, purpose]) => (
                  <div key={k} className="owner-doc" style={{ paddingBlock: 8 }}>
                    <span>
                      <b>{label}</b>
                      <small>{purpose}</small>
                    </span>
                    <button
                      type="button"
                      aria-pressed={g[k]}
                      aria-label={label + " · " + (g[k] ? t("Đang bật", "On") : t("Tắt", "Off"))}
                      onClick={() => toggleOneKey(k)}
                    >
                      {g[k] ? t("Đang bật", "On") : t("Tắt", "Off")}
                    </button>
                  </div>
                ))}
              </div>
              <button type="button" className="button" onClick={consentAction}>
                {consent
                  ? t("Rút đồng ý", "Withdraw consent")
                  : t("Đồng ý sử dụng dữ liệu", "Grant consent")}
              </button>
            </section>
            <article className="card">
              <h2>
                {s.loan
                  ? t("Chứng từ của tôi", "My documents")
                  : t("Việc cần theo dõi", "Follow-up actions")}
              </h2>
              <p>
                {t(
                  "Thao tác thử nghiệm cục bộ. Không có tệp nào được tải lên ngân hàng.",
                  "Local sample actions only. No files are uploaded to a bank.",
                )}
              </p>
              {locked && (
                <p>
                  {t(
                    "Hồ sơ đang khóa. Không thể thay đổi chứng từ.",
                    "This case is locked. Document changes are unavailable.",
                  )}
                </p>
              )}
              {documents.map(([name, , due]) => {
                const done = sent.includes(name[0]);
                return (
                  <div className="owner-doc" key={name[0]}>
                    <span>
                      {t(...name)}
                      <small>
                        {t("Hạn", "Due")} {due}/2026
                      </small>
                    </span>
                    <button
                      type="button"
                      disabled={locked || (!!s.loan && !consent)}
                      aria-pressed={done}
                      onClick={() => {
                        onInteract?.();
                        mark(
                          done
                            ? sent.filter((n) => n !== name[0])
                            : [...sent, name[0]],
                        );
                      }}
                    >
                      {done
                        ? locked
                          ? t("Đã ghi nhận", "Recorded")
                          : t("Hoàn tác", "Undo")
                        : s.loan
                          ? t("Nộp bản mẫu", "Submit sample")
                          : t("Đánh dấu xong", "Mark done")}
                    </button>
                  </div>
                );
              })}
              <small aria-live="polite">
                {sent.length}/{documents.length} ·{" "}
                {t("Đã đánh dấu trong phiên mẫu", "Marked in this sample session")}
              </small>
            </article>
          </div>
        )}

        {tab === "report" && (
          <article className="card owner-report">
            {isApprovedIndependent && verifiedAdvice.status === "APPROVED" ? (
              <>
                <div className="cc-advice-tags">
                  <span className="cc-chip cc-chip-det cc-mono">
                    {t("Theo dự báo gốc", "Baseline forecast")}
                  </span>
                  <span className="cc-chip cc-mono">
                    {t("Kết quả tư vấn mẫu đã chuẩn bị", "Prepared sample advice")}
                  </span>
                </div>
                <h2>{t(verifiedAdvice.fields.optionLabelVi, verifiedAdvice.fields.optionLabelEn)}</h2>
                <p className="cc-advice-lead">
                  {t(verifiedAdvice.fields.reasonVi, verifiedAdvice.fields.reasonEn)}
                </p>

                <dl className="cc-advice-grid">
                  <div>
                    <dt>{t("Nhu cầu gốc", "Baseline need")}</dt>
                    <dd>{amount(verifiedAdvice.fields.needVnd)}</dd>
                  </div>
                  {verifiedAdvice.planId && <>
                  <div>
                    <dt>{t("Khả năng đáp ứng", "Coverage")}</dt>
                    <dd>
                      {verifiedAdvice.fields.coverageVnd !== null
                        ? amount(verifiedAdvice.fields.coverageVnd)
                        : naText}
                    </dd>
                  </div>
                  <div>
                    <dt>{t("Tỷ lệ đáp ứng", "Coverage ratio")}</dt>
                    <dd>
                      {verifiedAdvice.fields.coveragePct !== null
                        ? `${verifiedAdvice.fields.coveragePct.toLocaleString("vi-VN")}%`
                        : naText}
                    </dd>
                  </div>
                  <div>
                    <dt>{t("Phần còn thiếu", "Remaining gap")}</dt>
                    <dd>
                      {verifiedAdvice.fields.shortageVnd !== null
                        ? amount(verifiedAdvice.fields.shortageVnd)
                        : naText}
                    </dd>
                  </div>
                  </>}
                </dl>

                <details className="cc-advice-details" open={tourStep === 6}>
                  <summary>
                    {verifiedAdvice.planId ? t("Chi phí, thời gian, nguồn trả và điều kiện", "Cost, tenor, repayment and conditions") : t("So sánh dòng tiền và rủi ro", "Cash flow comparison and risks")}
                  </summary>
                  <dl className="cc-advice-grid cc-advice-sub">
                    {verifiedAdvice.planId && <>
                    <div>
                      <dt>{t("Chi phí ước tính", "Estimated cost")}</dt>
                      <dd>
                        {verifiedAdvice.fields.costVnd !== null
                          ? amount(verifiedAdvice.fields.costVnd)
                          : naText}
                      </dd>
                    </div>
                    <div>
                      <dt>{t("Thời gian sử dụng vốn", "Usage period")}</dt>
                      <dd>
                        {verifiedAdvice.fields.usageDays !== null
                          ? `${verifiedAdvice.fields.usageDays} ${t("ngày", "days")}`
                          : naText}
                      </dd>
                    </div>
                    </>}
                    <div>
                      <dt>{verifiedAdvice.planId ? t("Nguồn trả dự kiến", "Repayment source") : t("Số dư cuối kỳ", "Closing balance")}</dt>
                      <dd>{t(verifiedAdvice.fields.repaymentSourceVi, verifiedAdvice.fields.repaymentSourceEn)}</dd>
                    </div>
                    <div>
                      <dt>{t("Rủi ro chính", "Key risk")}</dt>
                      <dd>{t(verifiedAdvice.fields.riskVi, verifiedAdvice.fields.riskEn)}</dd>
                    </div>
                    <div>
                      <dt>{t("Điều kiện áp dụng", "Conditions")}</dt>
                      <dd>{t(verifiedAdvice.fields.conditionsVi, verifiedAdvice.fields.conditionsEn)}</dd>
                    </div>
                  </dl>
                </details>

                <div className="cc-ai-summary">
                  <strong className="cc-mono">{t("Giải thích AI", "AI explanation")}</strong>
                  <p>{t(verifiedAdvice.fields.aiExplanationVi, verifiedAdvice.fields.aiExplanationEn)}</p>
                </div>

                <div
                  className={"cc-next-action " + (verifiedAdvice.planId ? "cc-next-credit" : "cc-next-noncredit")}
                >
                  <strong className="cc-mono">{t("Hành động tiếp theo", "Next action")}</strong>
                  {!requested && <p>{t(verifiedAdvice.fields.nextActionVi, verifiedAdvice.fields.nextActionEn)}</p>}
                  {verifiedAdvice.requestLoan ? (
                    requested ? (
                      <p className="cc-req-sent" role="status">
                        {t(
                          "Đã gửi nhu cầu mô phỏng. Chờ ngân hàng tiếp nhận (không tự động duyệt vay).",
                          "Simulated request sent. Awaiting bank intake (not automatic loan approval).",
                        )}
                      </p>
                    ) : deferred ? (
                      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                        <span role="status" className="cc-chip cc-chip-det">
                          {t("Đã lưu để tham khảo — chưa gửi nhu cầu vay.", "Saved for reference — no financing request sent.")}
                        </span>
                        <button type="button" onClick={() => setDeferred(false)}>
                          {t("Xem lại lựa chọn", "Show options")}
                        </button>
                      </div>
                    ) : (
                      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                        <button
                          type="button"
                          className="button"
                          onClick={() => openConfirm({ kind: "request-loan" })}
                        >
                          {t("Gửi nhu cầu vay", "Request financing")}
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeferred(true)}
                        >
                          {t("Để sau", "Not now")}
                        </button>
                      </div>
                    )
                  ) : !verifiedAdvice.planId && (
                    planReviewed ? (
                      <span role="status" className="cc-chip cc-chip-det">
                        {t("✓ Đã xác nhận xem kế hoạch · Không phát sinh vay", "✓ Plan reviewed · No financing requested")}
                      </span>
                    ) : (
                      <button
                        type="button"
                        className="button"
                        style={{ background: "#063729" }}
                        onClick={() => setPlanReviewed(true)}
                      >
                        {t("Đánh dấu đã xem kế hoạch", "Mark plan reviewed")}
                      </button>
                    )
                  )}
                  {requestError && (
                    <p role="alert" className="loss">
                      {t(
                        "Không gửi được. Kiểm tra lại quyền và phiên bản.",
                        "Request failed. Check consent and version.",
                      )}
                    </p>
                  )}
                </div>

                <details>
                  <summary>{t("Mã tham chiếu", "Reference")}</summary>
                  {verifiedAdvice.traceId}
                </details>
                <small className="cc-mono">
                  {t("Bản tư vấn", "Advice version")} {verifiedAdvice.reviewVersion} ·{" "}
                  {t("Không phải quyết định tín dụng", "Not a credit decision")}
                </small>
                <div className="owner-doc">
                  {!embedded && (
                    <button type="button" className="button" onClick={() => window.print()}>
                      {t("In hoặc lưu PDF", "Print or save PDF")}
                    </button>
                  )}
                  <button type="button" onClick={consentAction}>
                    {t("Rút đồng ý", "Withdraw consent")}
                  </button>
                </div>
              </>
            ) : isBlockedIndependent && verifiedAdvice.status === "BLOCKED" ? (
              <>
                <div className="cc-advice-tags">
                  <span className="cc-chip cc-chip-red cc-mono">
                    {t("Chưa phát hành · Đang khóa", "Held · Locked")}
                  </span>
                </div>
                <h2>
                  {verifiedAdvice.conflictDates
                    ? t("Xung đột ngày cần vốn", "Conflicting capital-need dates")
                    : t("Chưa đủ căn cứ nguồn trả", "Repayment source unverified")}
                </h2>
                <div className="cc-report-hold" role="status">
                  <p>{verifiedAdvice.conflictDates
                    ? t("Ngày trên dữ liệu và mốc từ quy tắc cũ chưa được đối chiếu. Chưa thể xác nhận phương án kịp hạn.", "The data and earlier rule dates differ. Timely funding cannot be confirmed.")
                    : t(verifiedAdvice.blockerReasonVi, verifiedAdvice.blockerReasonEn)}</p>
                  {verifiedAdvice.conflictDates && (
                    <p className="cc-mono" style={{ marginTop: 8 }}>
                      {t("Dữ liệu", "Data")}: {verifiedAdvice.conflictDates.data} ·{" "}
                      {t("Quy tắc cũ", "Legacy rule")}: {verifiedAdvice.conflictDates.legacyRule}
                    </p>
                  )}
                  {verifiedAdvice.shortageVnd !== null && (
                    <p className="loss" style={{ fontWeight: 700, marginTop: 8 }}>
                      {t("Nguồn trả còn thiếu", "Uncovered repayment")}:{" "}
                      {amount(verifiedAdvice.shortageVnd)}
                    </p>
                  )}
                </div>
                <div className="cc-next-action cc-next-noncredit">
                  <strong className="cc-mono">{t("Việc cần làm trước", "Required next steps")}</strong>
                  <p>{t(verifiedAdvice.nextStepsVi, verifiedAdvice.nextStepsEn)}</p>
                </div>
                <small className="cc-mono">
                  
                  {t("Không có hành động gửi vay cho hồ sơ bị khóa", "Financing requests locked for this case")}
                </small>
                <div className="owner-doc">
                  <button type="button" onClick={consentAction}>
                    {t("Rút đồng ý", "Withdraw consent")}
                  </button>
                </div>
              </>
            ) : !independentMode && consent && report ? (
              /* Original linked Audit flow preserved 100% */
              <>
                <div className="kicker">
                  CashCompass · {id} · V{report.version} · {report.when}
                </div>
                <h2>
                  {report.conditional
                    ? t("Tư vấn có điều kiện", "Conditional advice")
                    : t("Tư vấn đã kiểm tra", "Reviewed advice")}
                </h2>
                {report.conditional && (
                  <div className="cc-report-hold" role="status">
                    <b>{t("Chưa thể gửi nhu cầu vay", "Financing request unavailable")}</b>
                    <p>{report.text.split("\n").at(-1)}</p>
                  </div>
                )}
                <div className="report-text cc-report-sections">
                  {report.text
                    .split("\n")
                    .filter((_line, i, all) => !report.conditional || i !== all.length - 1)
                    .map((line, i) => (
                      <p key={i}>{line}</p>
                    ))}
                </div>
                {!embedded &&
                  (report.requested || report.request) &&
                  (report.requested ? (
                    <p role="status">
                      {t(
                        "Đã gửi nhu cầu. Chờ ngân hàng tiếp nhận.",
                        "Request sent. Awaiting bank intake.",
                      )}
                    </p>
                  ) : (
                    <button
                      type="button"
                      className="button"
                      disabled={sending}
                      onClick={async () => {
                        if (
                          !window.confirm(
                            t(
                              "Gửi nhu cầu vay mô phỏng để ngân hàng xem xét?",
                              "Send a simulated request for bank review?",
                            ),
                          )
                        )
                          return;
                        setSending(true);
                        setRequestError(false);
                        try {
                          await report.request?.();
                        } catch {
                          setRequestError(true);
                        } finally {
                          setSending(false);
                        }
                      }}
                    >
                      {t("Gửi nhu cầu vay", "Request financing")}
                    </button>
                  ))}
                {requestError && (
                  <p role="alert">
                    {t(
                      "Không gửi được. Kiểm tra lại phiên bản.",
                      "Request failed. Check the version.",
                    )}
                  </p>
                )}
                <div className={"cc-next-action " + (s.loan ? "cc-next-credit" : "cc-next-noncredit")}>
                  <b className="cc-mono">{t("Hành động tiếp theo", "Next action")}</b>
                  <p style={{ marginTop: 4 }}>
                    {report.conditional
                      ? t(
                          "Chỉ tham khảo. Cần xác định nguồn bù phần vốn thiếu trước khi đề nghị thẩm định; hiện chưa thể gửi nhu cầu.",
                          "Advisory only: confirm the uncovered funding before requesting appraisal.",
                        )
                      : s.loan
                        ? t(
                            "Bàn giao hồ sơ đầy đủ cho chuyên viên ngân hàng để tiếp nhận thẩm định chính thức (không tự động duyệt vay).",
                            "Hand off the verified file to your banking specialist for formal credit appraisal (not automatic loan approval).",
                          )
                        : t(
                            "Ưu tiên thực hiện kế hoạch không vay: thu hồi công nợ quá hạn và rà soát cấu trúc chi phí trước khi đánh giá lại.",
                            "Execute the non-credit action plan: collect overdue receivables and review operating costs before reassessing.",
                          )}
                  </p>
                </div>
                <small>
                  {t(
                    "Dữ liệu giả định · Không phải quyết định tín dụng",
                    "Synthetic data · Not a credit decision",
                  )}
                </small>
                <div className="owner-doc">
                  {!embedded && (
                    <button type="button" className="button" onClick={() => window.print()}>
                      {t("In hoặc lưu PDF", "Print or save PDF")}
                    </button>
                  )}
                  <button type="button" onClick={consentAction}>
                    {t("Rút đồng ý", "Withdraw consent")}
                  </button>
                </div>
                <small className="warning">
                  {t(
                    "Rút quyền khóa bản này và xóa bản nháp. Bản đã in hoặc lưu không thể thu hồi.",
                    "Withdrawal locks this report and clears the draft. Copies already saved or printed cannot be recalled.",
                  )}
                </small>
              </>
            ) : (
              <>
                <LockKeyhole aria-hidden="true" />
                <h2>{t("Chưa có tư vấn được phát hành", "No released advice")}</h2>
                <p>
                  {consent
                    ? t(
                        "Bạn có thể tiếp tục xem dòng tiền trong khi chờ kiểm tra.",
                        "You can explore cash flow while waiting for review.",
                      )
                    : missingConsentKeys.length === 1
                      ? t(
                          `Còn thiếu 1 quyền bắt buộc (${missingConsentKeys[0] === "customer_data" ? "dữ liệu dòng tiền" : "tra cứu CIC"}). Hãy bật đủ hai quyền ở mục Hồ sơ.`,
                          `Missing 1 required permission (${missingConsentKeys[0] === "customer_data" ? "cash flow" : "CIC inquiry"}). Enable both permissions in Files.`,
                        )
                      : t(
                          "Cần quyền sử dụng dữ liệu (cả dòng tiền và CIC C1) và một phiên bản đã được kiểm tra.",
                          "Both consents (cash flow and CIC C1) and a reviewed version are required.",
                        )}
                </p>
                <button type="button" onClick={() => open(consent ? "cash" : "files")}>
                  {consent
                    ? t("Xem dòng tiền", "View cash flow")
                    : t("Kiểm tra quyền", "Review consent")}
                </button>
              </>
            )}
          </article>
        )}
      </div>

      <nav aria-label={t("Không gian chủ doanh nghiệp", "Owner workspace")}>
        {sections.map(({ id: keyId, label, Icon }) =>
          embedded ? (
            <button
              type="button"
              key={keyId}
              aria-pressed={tab === keyId}
              onClick={() => open(keyId)}
            >
              <Icon aria-hidden="true" />
              {label}
            </button>
          ) : (
            <a
              key={keyId}
              href={route(keyId)}
              onClick={() => {
                onInteract?.();
                backToTop();
              }}
              aria-current={tab === keyId ? "page" : undefined}
            >
              <Icon aria-hidden="true" />
              {label}
            </a>
          ),
        )}
      </nav>

      {/* Native <dialog> modal for safe cancelable confirmation in independent SME mode */}
      <dialog
        ref={confirmDialogRef}
        className="cc-confirm-dialog"
        aria-labelledby={`confirm-title-${id}`}
        onClose={() => {
          setDialogAction(null);
          if (confirmDialogRef.current) confirmDialogRef.current.returnValue = "";
        }}
      >
        <h1 id={`confirm-title-${id}`}>
          {dialogAction?.kind === "request-loan"
            ? t("Gửi nhu cầu vay mô phỏng?", "Send simulated financing request?")
            : t("Rút quyền chia sẻ dữ liệu?", "Withdraw data consent?")}
        </h1>
        <p>
          {dialogAction?.kind === "request-loan"
            ? t(
                "Hành động này chỉ ghi nhận nhu cầu trong phiên demo SME hiện tại, không tạo hồ sơ vay thực tế và không gửi sang phiên RM.",
                "This only records a simulated request inside your current SME demo session. No real loan is submitted.",
              )
            : t(
                "Rút quyền sẽ ẩn ngay nội dung tư vấn và xóa trạng thái xác nhận trong phiên SME hiện tại.",
                "Withdrawing hides advice immediately and clears confirmations in this SME session.",
              )}
        </p>
        <form
          method="dialog"
          onSubmit={(e) => {
            e.preventDefault();
            runConfirmedDialogAction();
          }}
        >
          <button
            type="button"
            autoFocus
            onClick={() => {
              confirmDialogRef.current?.close();
              setDialogAction(null);
            }}
          >
            {t("Hủy", "Cancel")}
          </button>
          <button type="submit" className="button">
            {dialogAction?.kind === "request-loan"
              ? t("Xác nhận gửi", "Confirm request")
              : t("Xác nhận rút quyền", "Confirm withdrawal")}
          </button>
        </form>
      </dialog>
    </Root>
  );
}
