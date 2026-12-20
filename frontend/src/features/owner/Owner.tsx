import { useRef, useState } from "react";
import {
  ShieldCheck,
  LockKeyhole,
  ArrowRight,
  FileText,
  ChartNoAxesCombined,
  SlidersHorizontal,
} from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";

import type { GranularConsent } from "../advice/Advice";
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
type Props = {
  demoTab?: string;
  demoDelay?: number;
  onDelay?: (delay: number) => void;
  id: string;
  consent: boolean;
  granularConsent?: GranularConsent;
  onToggleGranular?: (key: keyof GranularConsent) => void;
  sent: string[];
  mark: (files: string[]) => void;
  locked: boolean;
  toggleConsent: () => void;
  report?: { text: string; version: number; when?: string; conditional?:boolean; requested:boolean; request?:(()=>Promise<unknown>) };
};
export function Owner({
  id,
  demoTab,
  demoDelay,
  onDelay,
  consent,
  granularConsent,
  onToggleGranular,
  toggleConsent,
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
  const t = useCopy(),
    { short, amount } = useMoney();
  const embedded = demoTab !== undefined;
  const query = new URLSearchParams(location.hash.split("?")[1]);
  const [sending,setSending]=useState(false);
  const [requestError,setRequestError]=useState(false);
  const [active, setActive] = useState(demoTab);
  const content = useRef<HTMLDivElement>(null);
  const [extra, invest] = useState(() => {
    const n = Number(query.get("extra"));
    return !embedded && n >= 0 && n <= 1000 && n % 10 === 0 ? n : 0;
  });
  const [localDelay, change] = useState(() =>
    embedded ? demoDelay ?? 0 : Number(query.get("delay")),
  );
  const requestedDelay = embedded && onDelay ? demoDelay ?? 0 : localDelay;
  const delay = id === "SME1091" && [1, 2, 4, 5].includes(requestedDelay)
    ? requestedDelay
    : 0;
  const [extended, extend] = useState(() => id === "SME1338" &&
    (embedded ? demoTab === "try" : query.get("extension") === "15"));
  function route(section: string, days = delay, funds = extra, later = extended) {
    const params = new URLSearchParams({ tab: section });
    if (later) params.set("extension", "15");
    if (days) params.set("delay", String(days));
    if (funds) params.set("extra", String(funds));
    return "#/owner/" + id + "?" + params;
  }
  function simulate(days: number, funds: number, later = extended) {
    extend(later);
    if (days !== delay) onDelay?.(days);
    if (!embedded || !onDelay) change(days);
    invest(funds);
    if (!embedded) history.replaceState(null, "", route("try", days, funds, later));
  }
  function backToTop() {
    if (embedded && content.current) content.current.scrollTop = 0;
    else window.scrollTo(0, 0);
  }
  function open(section: string) {
    if (embedded) setActive(section);
    else location.hash = route(section);
    backToTop();
  }
  const key = id as keyof typeof series;
  const s = samples[id],
    base = series[key],
    buffer = buffers[key];
  const first = base.findIndex((n) => n < 0) + 1,
    low = Math.min(...base);
  const documents = s.items.filter((i) => i[1] === "SME" && !i[3]);
  const next = (delay ? snapshots[delay].balances : base).map(
    // AP-SME1338-0037 moves from week 1 to week 3 (5 to 20 December).
    (v,week) => v + extra * 1e6 + (extended && week < 2 ? examples.SME1338.bill_id[0].amount : 0),
  );
  const need = Math.max(
    0,
    Math.ceil((buffer - Math.min(...next)) / 1e6) * 1e6,
  );
  const sections = [
    {
      id: "cash",
      label: t("Dòng tiền", "Cash flow"),
      Icon: ChartNoAxesCombined,
    },
    { id: "try", label: t("Kịch bản", "What-if"), Icon: SlidersHorizontal },
    {
      id: "files",
      label: t("Hồ sơ", "Files"),
      Icon: ShieldCheck,
    },
    { id: "report", label: t("Tư vấn", "Advice"), Icon: FileText },
  ];
  const current = sections.find(({ id }) => id === (embedded ? active : query.get("tab"))) ?? sections[0];
  const tab = current.id;
  const Root = embedded ? "section" : "main";
  const Title = embedded ? "h2" : "h1";
  const trough = base.indexOf(low) + 1;
  const firstNext = next.findIndex((n) => n < 0) + 1;
  const delta = need - s.need;
  function consentAction() {
    if (consent && !window.confirm(t(
      "Rút quyền sẽ khóa tư vấn, xóa bản nháp và đặt lại chứng từ mẫu. Bạn muốn tiếp tục?",
      "Withdrawal locks advice, clears the draft and resets sample files. Continue?",
    ))) return;
    toggleConsent();
  }
  return (
    <Root className={"owner cc-mobile" + (embedded ? " cc-embedded" : "")}>
      <div className="cc-content" ref={content}>
        <div className="cc-mobile-top">
          <Title>{tab === "cash" ? t("Dòng tiền của tôi", "My cash flow") : current.label}</Title>
          <small>{t("Giả lập", "Demo")}</small>
        </div>
        {tab === "cash" && (
          <>
            <section className="cc-balance">
              <span>{t("Âm tiền từ tuần ", "Negative balance from week ")}{first||"—"}</span>
              <strong title={amount(-low)}>{short(-low)}{t(" đồng", " VND")}</strong>
              <span>{t("Mức thiếu cao nhất ở tuần ", "Peak shortfall in week ")}{trough}</span>
              <div>{t("Dưới dự phòng từ tuần", "Below buffer from week")} <b>{base.findIndex(n=>n<buffer)+1||"—"}</b></div><div>{t("Ngày cần vốn", "Funding date")} <b>{s.due}</b></div>
            </section>
            <article className="cc-cash">
              <CashChart compact
                points={base.map((so_du_cuoi_vnd, i) => ({
                  tuan: i + 1,
                  so_du_cuoi_vnd,
                }))}
                buffer={buffer}
              />
              <button className="button cc-next" onClick={() => open("try")}>
                {t("Thử kịch bản", "Try a scenario")} <ArrowRight aria-hidden="true" />
              </button>
              {!embedded && <a className="back" href={"#/demo/"+id+"/intro"}>{t("Xem hướng dẫn tùy chọn","Optional walkthrough")}</a>}
              <dl className="cc-summary">
                <div><dt>{t("Dự phòng", "Safety buffer")}</dt><dd>{short(buffer)}</dd></div>
                <div><dt>{t("Nhu cầu gồm dự phòng", "Need including buffer")}</dt><dd>{short(s.need)}</dd></div>
              </dl>
              <small>{t(
                "Dự báo 26 tuần. Khoản thiếu cộng dự phòng, làm tròn đến triệu đồng. Đây chưa phải số tiền được duyệt vay.",
                "26-week forecast. Peak deficit plus buffer, rounded to millions of VND. This is not an approved loan.",
              )}</small>
              <details>
                <summary>{t("Bảng số dư 26 tuần", "26-week balances")}</summary>
                <div className="scroll" tabIndex={0}>
                  <table>
                    <thead>
                      <tr>
                        <th>{t("Tuần", "Week")}</th>
                        <th>{t("Số dư", "Balance")} (VND)</th>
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
              <small>{t("Dữ liệu mẫu ngày 03/12/2026", "Sample data as of 3 Dec 2026")} · {id}</small>
            </article>
          </>
        )}
        {tab === "try" && (
          <div className="simulator">
            <section className="owner-input">
              <div className="row">
                <h2>{t("Thử thay đổi", "Assumptions")}</h2>
                <button onClick={() => simulate(0, 0, false)}>{t("Đặt lại", "Reset")}</button>
              </div>
            {id === "SME1338" && <label>
              {t("Hạn trả nhà cung cấp", "Supplier payment date")}
              <select name="extension" value={extended ? 15 : 0} onChange={e => simulate(0, extra, e.target.value === "15")}>
                <option value={0}>{t("05/12/2026 · Đúng hạn", "5 Dec 2026 · Original date")}</option>
                <option value={15}>{t("20/12/2026 · Gia hạn 15 ngày", "20 Dec 2026 · 15 days later")}</option>
              </select>
              <small>{t("Giả định nhà cung cấp đồng ý dời khoản chi 383,94 triệu đồng sang tuần 3.", "Assumes the supplier agrees to defer VND 383.94m to week 3.")}</small>
            </label>}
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
            {delay > 0 && delay < 3 && <small>{t(...s.source)}</small>}
            <label>
              {t("Vốn bổ sung từ tuần 1", "Equity from week 1")} ·{" "}
              {amount(extra * 1e6)}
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
              <small>{t("Vốn thêm chỉ cộng một lần vào số dư đầu kỳ. Hồ sơ gốc được giữ nguyên.", "Equity is added once to opening cash. Your original case stays unchanged.")}</small>
            </section>
            {delay || extra || extended ? (
              <p className="cc-impact" role="status">
                {delay > 0 && delay < 3 && extra === 0
                  ? t("Hóa đơn này đến hạn ở tuần 11, sau đáy tuần 4. Thu chậm kéo dài thời gian âm nhưng mức thiếu cao nhất giữ nguyên.", "The invoice is due in week 11, after the week 4 low. The delay extends the shortfall without changing its peak.")
                  : <>
                      {delta === 0 ? t("Nhu cầu giữ nguyên.", "Funding need is unchanged.") :
                        (delta > 0 ? t("Cần thêm ", "Additional funding of ") : t("Nhu cầu giảm ", "Funding need falls by ")) + short(Math.abs(delta)) + t(" đồng.", " VND.")}
                      {" "}{firstNext ? t("Số dư âm từ tuần ", "Negative balance from week ") + firstNext + "." : t("Số dư không âm trong 26 tuần.", "No negative balance over 26 weeks.")}
                    </>}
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
              <h2>{t("Quyền dữ liệu", "Data consent (S7)")}</h2>
              <span className="cc-chip cc-chip-sme cc-mono">PDPL 91/2025</span>
            </div>
            <p>
              {consent
                ? t(
                    "Bạn đã cấp đủ quyền tư vấn. Rút một trong hai quyền sẽ khóa tư vấn, xóa nháp và đặt lại chứng từ mẫu.",
                    "Required consent granted. Withdrawing either permission locks advice, clears drafts and resets sample files.",
                  )
                : t(
                    "Bật 2 quyền bắt buộc để nhóm tư vấn xử lý hồ sơ. Bạn vẫn xem được dòng tiền khi chưa cấp quyền.",
                    "Enable the 2 required permissions to allow advisory processing. Cash flow stays visible without consent.",
                  )}
            </p>
            <div style={{ display: "grid", gap: 8, marginBlock: 10 }}>
              {(
                [
                  ["customer_data", t("Xử lý dữ liệu dòng tiền", "Cashflow data")],
                  ["cic_app_c1", t("Tra cứu CIC (C1)", "CIC inquiry (C1)")],
                ] as const
              ).map(([key, label]) => (
                <div key={key} className="owner-doc" style={{ paddingBlock: 6 }}>
                  <span>
                    <b className="cc-mono" style={{ fontSize: 12 }}>{key}</b>
                    <small>{label}</small>
                  </span>
                  <button
                    type="button"
                    aria-pressed={g[key]}
                    onClick={() => (onToggleGranular ? onToggleGranular(key) : consentAction())}
                  >
                    {g[key] ? t("Đang bật", "On") : t("Tắt", "Off")}
                  </button>
                </div>
              ))}
            </div>
            <button className="button" onClick={consentAction}>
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
                "Thử thao tác với dữ liệu mẫu. Không có tệp nào được tải lên ngân hàng.",
                "Sample actions only. No files are uploaded to a bank.",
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
                    disabled={locked || (!!s.loan && !consent)}
                    aria-pressed={done}
                    onClick={() =>
                      mark(
                        done
                          ? sent.filter((n) => n !== name[0])
                          : [...sent, name[0]],
                      )
                    }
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
              {t(
                "Đã đánh dấu trong phiên mẫu",
                "Marked in this sample session",
              )}
            </small>
          </article>

        </div>
      )}
      {tab === "report" && (
        <article className="card owner-report">
          {consent && report ? (
            <>
              <div className="kicker">
                CashCompass · {id} · V{report.version} · {report.when}
              </div>
              <h2>{report.conditional?t("Tư vấn có điều kiện","Conditional advice"):t("Tư vấn đã kiểm tra", "Reviewed advice")}</h2>
              {report.conditional&&<div className="cc-report-hold" role="status"><b>{t("Chưa thể gửi nhu cầu vay","Financing request unavailable")}</b><p>{report.text.split("\n").at(-1)}</p></div>}
              <div className="report-text cc-report-sections">{report.text.split("\n").filter((_line,i,all)=>!report.conditional||i!==all.length-1).map((line,i)=><p key={i}>{line}</p>)}</div>
              {!embedded&&(report.requested||report.request)&&(report.requested?<p role="status">{t("Đã gửi nhu cầu. Chờ ngân hàng tiếp nhận.","Request sent. Awaiting bank intake.")}</p>:
                <button className="button" disabled={sending} onClick={async()=>{
                  if(!window.confirm(t("Gửi nhu cầu vay mô phỏng để ngân hàng xem xét?","Send a simulated request for bank review?")))return;
                  setSending(true);setRequestError(false);
                  try{await report.request?.();}catch{setRequestError(true);}finally{setSending(false);}
                }}>{t("Gửi nhu cầu vay","Request financing")}</button>)}
              {requestError&&<p role="alert">{t("Không gửi được. Kiểm tra lại phiên bản.","Request failed. Check the version.")}</p>}

              <div
                style={{
                  padding: 12,
                  borderRadius: 12,
                  background: s.loan ? "var(--soft)" : "var(--gold-soft)",
                  border: "1px solid var(--border)",
                  fontSize: 13,
                }}
              >
                <b className="cc-mono">
                  {t("Hành động tiếp theo", "Next action")}
                </b>
                <p style={{ marginTop: 4 }}>
                  {report.conditional?t("Chỉ tham khảo. Cần xác định nguồn bù phần vốn thiếu trước khi đề nghị thẩm định; hiện chưa thể gửi nhu cầu.","Advisory only: confirm the uncovered funding before requesting appraisal.") : s.loan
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
                {!embedded && <button className="button" onClick={() => window.print()}>
                  {t("In hoặc lưu PDF", "Print or save PDF")}
                </button>}
                <button onClick={consentAction}>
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
              <h2>
                {t("Chưa có tư vấn được phát hành", "No released advice")}
              </h2>
              <p>
                {consent
                  ? t(
                      "Bạn có thể tiếp tục xem dòng tiền trong khi chờ kiểm tra.",
                      "You can explore cash flow while waiting for review.",
                    )
                  : t(
                      "Cần quyền sử dụng dữ liệu và một phiên bản đã được kiểm tra.",
                      "A current consent and a reviewed version are required.",
                    )}
              </p>
              <button onClick={() => open(consent ? "cash" : "files")}>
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
        {sections.map(({ id: key, label, Icon }) => embedded ? (
          <button key={key} aria-pressed={tab === key} onClick={() => open(key)}>
            <Icon aria-hidden="true" />{label}
          </button>
        ) : (
          <a key={key} href={route(key)} onClick={backToTop} aria-current={tab === key ? "page" : undefined}>
            <Icon aria-hidden="true" />{label}
          </a>
        ))}
      </nav>
    </Root>
  );
}

