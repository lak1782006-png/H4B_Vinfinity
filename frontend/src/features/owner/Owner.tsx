import { useState } from "react";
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
import { series } from "../landing/sample";
import { CashChart } from "../forecast/CashChart";
import { Comparison } from "../simulation/Comparison";
import { snapshots } from "../simulation/publicData";
import { samples } from "../advice/samples";
import "../../styles/owner.css";

const buffers = {
  SME0009: 345848000,
  SME1091: 877044000,
  SME0007: 271922000,
  SME1338: 30000000,
};
type Props = {
  id: string;
  consent: boolean;
  sent: string[];
  mark: (files: string[]) => void;
  locked: boolean;
  toggleConsent: () => void;
  report?: { text: string; version: number; when?: string };
};
export function Owner({
  id,
  consent,
  toggleConsent,
  report,
  sent,
  mark,
  locked,
}: Props) {
  const t = useCopy(),
    { short, amount } = useMoney();
  const [tab, open] = useState("cash");
  const [extra, invest] = useState(0);
  const [delay, change] = useState(0);

  const key = id as keyof typeof series;
  const s = samples[id],
    base = series[key],
    buffer = buffers[key];
  const first = base.findIndex((n) => n < 0) + 1,
    low = Math.min(...base);
  const documents = s.items.filter((i) => i[1] === "SME" && !i[3]);
  const next = (delay ? snapshots[delay].balances : base).map(
    (v) => v + extra * 1e6,
  );
  const need = Math.max(
    0,
    (delay ? snapshots[delay].need : s.need) - extra * 1e6,
  );
  const sections = [
    {
      id: "cash",
      label: t("Dòng tiền", "Cash flow"),
      Icon: ChartNoAxesCombined,
    },
    { id: "try", label: t("Thử kịch bản", "What-if"), Icon: SlidersHorizontal },
    {
      id: "files",
      label: t("Hồ sơ và quyền", "Files & consent"),
      Icon: ShieldCheck,
    },
    { id: "report", label: t("Tư vấn", "Advice"), Icon: FileText },
  ];
  function consentAction() {
    toggleConsent();
  }
  return (
    <main className="wrap workspace owner">
      <div className="row owner-title">
        <div>
          <div className="kicker">
            {t(
              "Chủ doanh nghiệp · Dữ liệu giả lập",
              "Business owner · Sample data",
            )}{" "}
            · {id}
          </div>
          <h1>{t("Dòng tiền của tôi", "My cash flow")}</h1>
        </div>
        <a href={"#/advice/" + id}>
          {t("Về bản demo RM", "Back to RM demo")} ↗
        </a>
      </div>
      <nav aria-label={t("Không gian chủ doanh nghiệp", "Owner workspace")}>
        {sections.map(({ id, label, Icon }) => (
          <button key={id} aria-pressed={tab === id} onClick={() => open(id)}>
            <Icon />
            {label}
          </button>
        ))}
      </nav>
      {tab === "cash" && (
        <>
          <section className="owner-hero">
            <div>
              <span>{t("Nhu cầu gồm dự phòng", "Need including buffer")}</span>
              <strong>{short(s.need)}</strong>
              <small>
                {t("Ngày cần vốn", "Need date")} · {s.due}
              </small>
            </div>
            <div>
              <span>{t("Tuần đầu âm", "First negative week")}</span>
              <strong>
                {t("Tuần", "Week")} {first}
              </strong>
              <small>
                {t("Đáy tại tuần", "Lowest point in week")}{" "}
                {base.indexOf(low) + 1}
              </small>
            </div>
            <div>
              <span>{t("Thiếu hụt lớn nhất", "Peak deficit")}</span>
              <strong>{short(-low)}</strong>
              <small>
                {t("Dự phòng", "Buffer")} · {short(buffer)}
              </small>
            </div>
          </section>
          <div className="owner-grid">
            <article className="card">
              <CashChart
                points={base.map((so_du_cuoi_vnd, i) => ({
                  tuan: i + 1,
                  so_du_cuoi_vnd,
                }))}
                buffer={buffer}
              />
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
            </article>
            <aside className="card">
              <h2>{t("Việc cần xem", "Next steps")}</h2>
              <button onClick={() => open("files")}>
                <ShieldCheck />
                <span>
                  {consent
                    ? t("Đã cấp quyền dữ liệu", "Consent granted")
                    : t("Xem quyền sử dụng dữ liệu", "Review data consent")}
                </span>
                <ArrowRight />
              </button>
              <button onClick={() => open("report")}>
                <FileText />
                <span>
                  {report
                    ? t("Xem tư vấn đã duyệt", "Read approved advice")
                    : t("Chưa có tư vấn được phát hành", "No released advice")}
                </span>
                <ArrowRight />
              </button>
              <button onClick={() => open("try")}>
                <SlidersHorizontal />
                <span>
                  {t("Thử thay đổi dòng tiền", "Explore cash changes")}
                </span>
                <ArrowRight />
              </button>
              <details>
                <summary>
                  {t(
                    "Vì sao cần nhiều hơn khoản thiếu?",
                    "Why is need higher than the gap?",
                  )}
                </summary>
                <p>
                  {t(
                    "Nhu cầu mẫu cộng thêm dự phòng vào mức thiếu lớn nhất rồi làm tròn. Đây không phải hạn mức được duyệt.",
                    "Sample need adds a buffer to the largest shortfall, then rounds. It is not an approved credit limit.",
                  )}
                </p>
              </details>
            </aside>
          </div>
        </>
      )}
      {tab === "try" && (
        <div className="owner-grid simulator">
          <Comparison
            base={base}
            next={next}
            baseNeed={s.need}
            need={need}
            outside={delay ? snapshots[delay].outside : 0}
          />
          <section className="card owner-input">
            <h2>{t("Thử thay đổi", "Change assumptions")}</h2>
            {id === "SME1091" && (
              <label>
                {t("Thời gian chậm thu", "Receipt delay")}
                <select
                  value={delay}
                  onChange={(e) => change(Number(e.target.value))}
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
            {delay > 0 && delay < 3 && <p>AR-SME1091-0061</p>}
            <label>
              {t("Vốn bổ sung từ tuần 1", "Equity from week 1")} ·{" "}
              {amount(extra * 1e6)}
              <input
                type="range"
                min="0"
                max="1000"
                step="10"
                value={extra}
                aria-valuetext={amount(extra * 1e6)}
                onChange={(e) => invest(Number(e.target.value))}
              />
            </label>
            <button
              onClick={() => {
                invest(0);
                change(0);
              }}
            >
              {t("Đặt lại", "Reset")}
            </button>
            <p>
              {t(
                "Mô phỏng cộng vốn một lần vào số dư đầu kỳ. Không thay đổi hồ sơ hoặc tư vấn.",
                "Equity is added once at the start. This does not change your case or advice.",
              )}
            </p>
          </section>
        </div>
      )}
      {tab === "files" && (
        <div className="owner-grid">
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
          <section className="card">
            <h2>{t("Quyền dữ liệu", "Data consent")}</h2>
            <p>
              {consent
                ? t(
                    "Bạn đã cho phép xử lý dữ liệu để tư vấn. Rút quyền sẽ khóa tư vấn hiện tại, xóa bản nháp và đặt lại chứng từ mẫu. Cấp lại cần duyệt phiên bản mới.",
                    "Consent granted. Withdrawal locks advice, clears the draft and resets sample files. A new review is required after regrant.",
                  )
                : t(
                    "Cấp quyền cho nhóm tư vấn xử lý dữ liệu hồ sơ mẫu. Bạn vẫn xem được dòng tiền khi chưa cấp quyền.",
                    "Allow the team to process sample case data for advice. Cash flow remains accessible without consent.",
                  )}
            </p>
            <button className="button" onClick={consentAction}>
              {consent
                ? t("Rút đồng ý", "Withdraw consent")
                : t("Đồng ý sử dụng dữ liệu", "Grant consent")}
            </button>
          </section>
        </div>
      )}
      {tab === "report" && (
        <article className="card owner-report">
          {consent && report ? (
            <>
              <div className="kicker">
                CashCompass · {id} · V{report.version} · {report.when}
              </div>
              <h2>{t("Tư vấn đã kiểm tra", "Reviewed advice")}</h2>
              <p className="report-text">{report.text}</p>
              <small>
                {t(
                  "Dữ liệu giả định · Không phải quyết định tín dụng",
                  "Synthetic data · Not a credit decision",
                )}
              </small>
              <div className="owner-doc">
                <button className="button" onClick={() => window.print()}>
                  {t("In hoặc lưu PDF", "Print or save PDF")}
                </button>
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
              <LockKeyhole />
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
    </main>
  );
}
