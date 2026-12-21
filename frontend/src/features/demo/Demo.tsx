import { ArrowLeft, ArrowRight, RotateCcw, X } from "lucide-react";
import type { AnalyzeResponse } from "../../api/cashcompassApi";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { useStories } from "../landing/Journey";
import { series } from "../landing/sample";

export function Demo() {
  const t = useCopy(),
    { short } = useMoney(),
    stories = useStories();
  return (
    <main className="wrap demo">
      <div className="kicker">
        {t("Dữ liệu giả lập · 26 tuần", "Synthetic data · 26 weeks")}
      </div>
      <h1>{t("Chọn một tình huống", "Choose a cash flow story")}</h1>
      <p>
        {t(
          "Mở từng hồ sơ với vai trò RM mô phỏng hoặc đi lần lượt từ 01 đến 04.",
          "Explore any case as a simulated RM or follow the tour from 01 to 04.",
        )}
      </p>
      <div className="tiles">
        {stories.map(({ id, label, icon: Icon }, i) => {
          const v = series[id],
            lo = Math.min(...v),
            hi = Math.max(...v, 0),
            y = (n: number) => 6 + ((hi - n) * 66) / (hi - lo);
          return (
            <a key={id} href={"#/demo/" + id}>
              <div>
                <span>
                  <Icon /> 0{i + 1} · {id}
                </span>
                <ArrowRight />
              </div>
              <h2>{label}</h2>
              <svg viewBox="0 0 310 80" aria-hidden="true">
                <path
                  d={"M5 " + y(0) + " H305"}
                  stroke="var(--muted)"
                  strokeDasharray="4 4"
                />
                <polyline
                  points={v
                    .map((n, k) => [5 + k * 12, y(n)].join(","))
                    .join(" ")}
                  stroke="var(--line)"
                  fill="none"
                  strokeWidth="2.5"
                  strokeLinejoin="round"
                />
                <circle
                  cx={5 + v.indexOf(lo) * 12}
                  cy={y(lo)}
                  r="4"
                  fill="var(--red)"
                />
              </svg>
              <div>
                <small>
                  {t("Tuần đầu âm", "First negative week")} ·{" "}
                  {v.findIndex((n) => n < 0) + 1}
                </small>
                <strong>
                  {t("Đáy", "Low")} {short(lo)}
                </strong>
              </div>
            </a>
          );
        })}
      </div>
      <div className="demo-links">
        <a className="button" href="#/rm">
          {t("Danh mục RM", "RM portfolio")} <ArrowRight />
        </a>
        <a className="button" href="#try">
          {t("Tự thử với dữ liệu mẫu", "Try a sample scenario")} <ArrowRight />
        </a>
        <a className="button" href="#/advice/SME1091">
          {t("Hồ sơ mẫu", "Sample advice")} <ArrowRight />
        </a>
        <a className="button" href="#/owner">
          {t("Chủ doanh nghiệp", "Business owner")} <ArrowRight />
        </a>
        <a href="#/forecast">
          {t("Mở dự báo tự do", "Explore forecasts freely")}
        </a>
      </div>
    </main>
  );
}

export function Guide({
  id,
  data,
  sim,
  exit,
  reset,
}: {
  id: string;
  data: AnalyzeResponse | null;
  sim: boolean;
  exit: () => void;
  reset: () => void;
}) {
  const t = useCopy(),
    stories = useStories(),
    { amount } = useMoney();
  const i = stories.findIndex((s) => s.id === id),
    story = stories[i],
    next = stories[i + 1];
  const decision = data?.decision,
    primary = decision?.primary_product,
    other = decision?.vpbank_alternative;
  const week = (n: number) =>
    data?.cashflow_26w.find((r) => r.tuan === n)?.so_du_cuoi_vnd;
  const end = week(26),
    mid = week(13);
  return (
    <aside className="tour" aria-label={t("Hướng dẫn", "Guided tour")}>
      <div className="tour-head">
        <a href="#/demo">
          {t("Đổi tình huống", "Case menu")} · 0{i + 1}/04
        </a>
        <div aria-hidden="true">
          {stories.map((s, k) => (
            <i key={s.id} className={k <= i ? "done" : ""} />
          ))}
        </div>
        <button onClick={exit}>
          <X />
          {t("Thoát hướng dẫn", "Exit tour")}
        </button>
      </div>
      <h2>{story.question}</h2>
      <p>
        {id === "SME1091"
          ? t(
              "Trong Mô phỏng, lần lượt tính một hóa đơn trễ 14 ngày và tất cả khoản thu trễ 14 ngày. So sánh hai dòng trong lịch sử.",
              "Open What-if and run both 14-day delays. Compare one invoice with all receipts in the history.",
            )
          : id === "SME1338"
            ? t(
                "Trong Mô phỏng, thử gia hạn AP-SME1338-0037 thêm 15 ngày từ thứ Bảy 05/12/2026. Kiểm tra ngày mới và số tiền vẫn còn thiếu.",
                "Open What-if and extend AP-SME1338-0037 by 15 days from Saturday, 5 Dec 2026. Check the new date and remaining gap.",
              )
            : story.desc}
      </p>
      {data && !sim && (
        <div className="tour-facts">
          {id === "SME0009" && (
            <>
              {primary &&
                other &&
                [primary, other].map((p) => (
                  <span key={p.product_id}>
                    {p.provider} · {p.disbursement_days} {t("ngày", "days")}
                  </span>
                ))}
              <span>
                {t(
                  "Tuần 21 · Cần xác minh nguồn trả riêng",
                  "Week 21 · Verify a specific repayment source",
                )}
              </span>
            </>
          )}
          {id === "SME0007" && mid != null && end != null && (
            <>
              <span>W13 · {amount(mid)}</span>
              <span>W26 · {amount(end)}</span>
            </>
          )}
          {id === "SME1091" && (
            <span>AR-SME1091-0061 · {t("Dự kiến thu", "Due")} 11/02/2027</span>
          )}
          {id === "SME1338" &&
            decision?.merged_document_checklist
              .filter((d) => d.status === "missing")
              .map((d) => (
                <span key={d.item_code}>
                  {t("Thiếu", "Missing")} · <b lang="vi">{d.title_vi}</b>
                </span>
              ))}
        </div>
      )}
      {id === "SME0007" &&
        !sim &&
        decision?.recommendation_type === "DO_NOT_BORROW_STRUCTURAL" && (
          <p lang="vi">{decision.rationale_vi}</p>
        )}
      <div className="tour-actions">
        {i > 0 && (
          <a href={"#/demo/" + stories[i - 1].id}>
            <ArrowLeft /> {t("Ca trước", "Previous")}
          </a>
        )}
        <button onClick={reset}>
          <RotateCcw />
          {t("Về dự báo gốc", "Reset to baseline")}
        </button>
        {next ? (
          <a className="button" href={"#/demo/" + next.id}>
            {t("Ca tiếp", "Next case")} <ArrowRight />
          </a>
        ) : (
          <button className="button" onClick={exit}>
            {t("Kết thúc", "Finish")} <ArrowRight />
          </button>
        )}
      </div>
    </aside>
  );
}
