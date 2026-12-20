import {
  ArrowUpRight,
  CalendarDays,
  FileSearch,
  PlayCircle,
  RotateCcw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  TriangleAlert,
} from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { useStories } from "../landing/Journey";
import { samples } from "../advice/samples";
import type { useSampleSession } from "../advice/Advice";
import { series } from "../landing/sample";
import {
  MASKED_NAMES,
  ML_META,
  SF03_EVIDENCE,
  type DemoCaseId,
} from "./mockAdapter";

export function Portfolio({
  session,
  query,
  setQuery,
  filter,
  setFilter,
  onResetRm,
  basePrefix = "",
  samplePreSeeded = false,
}: {
  session: ReturnType<typeof useSampleSession>;
  query: string;
  setQuery: (v: string) => void;
  filter: string;
  setFilter: (v: string) => void;
  onResetRm?: () => void;
  basePrefix?: string;
  samplePreSeeded?: boolean;
}) {
  const t = useCopy();
  const { short } = useMoney();

  const cases = useStories()
    .map((story) => {
      const id = story.id as DemoCaseId;
      return {
        ...story,
        ...samples[story.id],
        masked: MASKED_NAMES[id],
        ml: ML_META[id],
        sf03: SF03_EVIDENCE[id],
        days:
          (Date.parse(samples[story.id].due.split("/").reverse().join("-")) -
            Date.parse("2026-12-03")) /
          86400000,
      };
    })
    .sort((a, b) => a.days - b.days);

  const urgent = cases.filter((c) => c.days <= 7);
  const heldCount = cases.filter((c) => c.sf03.hasHold).length;
  const anomalyCount = cases.filter((c) => c.ml.anomalyFlag).length;

  const normalize = (s: string) =>
    s
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replaceAll("đ", "d");

  const visible = cases.filter(
    (c) =>
      (filter === "all" ||
        c.scope === filter ||
        (filter === "urgent" && c.days <= 7) ||
        (filter === "sf03" && c.sf03.hasHold)) &&
      normalize(c.id + " " + c.label + " " + c.masked.vi).includes(
        normalize(query.trim()),
      ),
  );
  const total = cases.reduce((sum, c) => sum + c.need, 0);

  return (
    <main className="wrap workspace portfolio">
      <div className="row portfolio-title" style={{ flexWrap: "wrap", gap: 14 }}>
        <div>
          <div className="cc-kicker-row" style={{ marginBottom: 6 }}>
            <span className="cc-chip cc-chip-gold cc-mono">
              {t("BF-01 · DANH MỤC RM · PII ĐÃ CHE", "BF-01 · RM PORTFOLIO · PII MASKED")}
            </span>
            {samplePreSeeded && (
              <span className="cc-chip cc-chip-sme">
                <ShieldCheck aria-hidden="true" />
                {t(
                  "Dữ liệu mẫu · Doanh nghiệp đã chia sẻ từ trước",
                  "Sample data · Shared by business beforehand",
                )}
              </span>
            )}
            <span className="cc-chip cc-chip-ai">
              <Sparkles aria-hidden="true" />
              {t("Cold-Start ML (D-13)", "Cold-Start ML (D-13)")}
            </span>
          </div>
          <h1>{t("Danh mục khách hàng", "Client portfolio")}</h1>
        </div>
        <div className="row" style={{ flexWrap: "wrap", gap: 10 }}>
          {onResetRm && (
            <button type="button" onClick={onResetRm} className="rg-reset-btn">
              <RotateCcw aria-hidden="true" style={{ width: 15, height: 15 }} />
              {t("Đặt lại phiên RM", "Reset RM session")}
            </button>
          )}
          <a
            href="#/demo/cases"
            className="button"
            style={{
              background: "var(--soft)",
              color: "var(--ink)",
              border: "1px solid var(--border)",
            }}
          >
            <PlayCircle aria-hidden="true" />
            {t("Xem 4 tình huống SME", "View 4 SME stories")}
          </a>
          <span className="cc-chip cc-mono">
            <CalendarDays aria-hidden="true" />
            03/12/2026
          </span>
        </div>
      </div>

      <div
        className="portfolio-summary"
        style={{ gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))" }}
      >
        <section>
          <span>{t("Nhu cầu vốn · 26 tuần", "Funding need · 26 weeks")}</span>
          <strong>{short(total)}</strong>
          <div className="composition">
            {cases.map((c) => (
              <i
                key={c.id}
                title={c.id + " · " + short(c.need)}
                style={{ flex: c.need }}
              />
            ))}
          </div>
          <small>
            {t(
              "Tổng nhu cầu gồm dự phòng của 4 hồ sơ mẫu",
              "Total need including buffers across four samples",
            )}
          </small>
        </section>
        <section>
          <span>{t("Cần vốn trong 7 ngày", "Funding due in 7 days")}</span>
          <strong>
            {urgent.length} / {cases.length}
          </strong>
          <button
            type="button"
            onClick={() => {
              setFilter("urgent");
              setQuery("");
            }}
          >
            {t("Xem hồ sơ sắp đến hạn", "Show upcoming cases")} <ArrowUpRight />
          </button>
        </section>
        <section>
          <span>{t("Cảnh báo SF-03 & Anomaly", "SF-03 & Anomaly flags")}</span>
          <strong>
            {heldCount} / {cases.length}
          </strong>
          <small>
            {anomalyCount}{" "}
            {t("hồ sơ có cờ Anomaly quá khứ", "cases with past-only anomaly flag")}
          </small>
          <button
            type="button"
            onClick={() => {
              setFilter("sf03");
              setQuery("");
            }}
          >
            {t("Lọc hồ sơ cần xác minh", "Filter unverified")} <ShieldAlert />
          </button>
        </section>
        <section>
          <span>{t("Ưu tiên hôm nay", "First up today")}</span>
          <h2>{cases[0].label}</h2>
          <p className="cc-mono" style={{ fontSize: 13 }}>
            {cases[0].id} · {cases[0].due}
          </p>
          <a href={`#${basePrefix}/forecast/${cases[0].id}`}>
            {t("Mở dự báo", "View forecast")} <ArrowUpRight />
          </a>
        </section>
      </div>

      <p
        className="note"
        style={{ fontSize: 13, marginTop: 14, display: "flex", gap: 8, alignItems: "center" }}
      >
        <Sparkles aria-hidden="true" style={{ color: "var(--ai)" }} />
        <span>
          {t(
            "Chỉ báo Cashflow Health Score (0–100) và Anomaly sử dụng Chế độ 1 Cold-Start (D-13 / BRD §9.3C): không dùng CIC/BCTC, không tuyên bố AUC/hit-rate hay PD, và KHÔNG ghi đè dòng tiền B(k) hay Phụ lục A.",
            "Cashflow Health Score (0–100) and Anomaly use D-13 Cold-Start Mode (BRD §9.3C): no CIC/FS inputs, no AUC/hit-rate or PD claims, and never override B(k) or Appendix A.",
          )}
        </span>
      </p>

      <div className="portfolio-tools">
        <div role="group" aria-label={t("Lọc hồ sơ", "Filter cases")}>
          {[
            ["all", t("Tất cả", "All")],
            ["urgent", t("Trong 7 ngày", "Within 7 days")],
            ["sf03", t("Cần xác minh SF-03", "SF-03 hold")],
            ["market", t("Thị trường", "Market")],
            ["vpbank", t("Chỉ VPBank", "VPBank only")],
          ].map(([key, label]) => (
            <button
              type="button"
              key={key}
              aria-pressed={filter === key}
              onClick={() => setFilter(key)}
            >
              {label}
            </button>
          ))}
        </div>
        <label>
          <Search aria-hidden="true" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            aria-label={t("Tìm hồ sơ", "Search cases")}
            placeholder={t("Tìm mã hoặc tình huống", "Search ID or case")}
          />
        </label>
      </div>

      <div className="portfolio-rows">
        <div
          className="portfolio-row headings"
          style={{ gridTemplateColumns: "minmax(220px, 1.8fr) 115px 120px 140px 110px 150px" }}
        >
          <span>{t("Hồ sơ (đã che PII)", "Case (PII masked)")}</span>
          <span>{t("Ngày cần vốn", "Need date")} ↑</span>
          <span>{t("Dòng tiền", "Cash flow")}</span>
          <span>{t("Tín hiệu AI (D-13)", "AI signal (D-13)")}</span>
          <span>{t("Nhu cầu", "Need")}</span>
          <span>{t("Tình trạng / Mở", "Status / Open")}</span>
        </div>
        {visible.map(({ id, label, icon: Icon, due, need, days, scope, masked, ml, sf03 }) => {
          const values = series[id];
          const lo = Math.min(...values);
          const hi = Math.max(...values, 0);
          const y = (v: number) => 4 + (36 * (hi - v)) / Math.max(1, hi - lo);
          const file = session.files[id];
          const v = file.state;
          const state = file.withdrawn
            ? t("Rút quyền", "Withdrawn")
            : v?.loan === "REQUESTED"
              ? t("Đã gửi nhu cầu", "Requested")
              : v?.visible
                ? t("Đã phát hành", "Released")
                : v?.status === "CHANGES_REQUESTED"
                  ? t("Cần sửa", "Revise")
                  : v?.status === "REJECTED"
                    ? t("Từ chối", "Rejected")
                    : v?.status === "PENDING_REVIEW"
                      ? t("Chờ duyệt", "In review")
                      : samples[id].repaymentBlocked
                        ? t("Có ngoại lệ", "Exception")
                        : v
                          ? t("Quyền mẫu sẵn", "Sample shared")
                          : t("Chờ quyền", "Needs consent");
          const tone =
            file.withdrawn || v?.status === "REJECTED" || samples[id].repaymentBlocked
              ? "cc-chip-red"
              : v?.status === "CHANGES_REQUESTED" || v?.status === "PENDING_REVIEW"
                ? "cc-chip-gold"
                : v?.visible
                  ? "cc-chip-det"
                  : "cc-chip-sme";
          const forecastHref = `#${basePrefix}/forecast/${id}`;
          return (
            <article
              className="portfolio-row"
              key={id}
              style={{
                gridTemplateColumns: "minmax(220px, 1.8fr) 115px 120px 140px 110px 150px",
              }}
            >
              <a className="client" href={forecastHref}>
                <Icon aria-hidden="true" />
                <span>
                  {label}
                  <small className="cc-mono">
                    {id} · {t(masked.vi, masked.en)} ·{" "}
                    {scope === "market" ? t("Thị trường", "Market") : "VPBank"}
                  </small>
                </span>
              </a>
              <span>
                {due}
                <small className={days <= 7 ? "soon" : ""}>
                  {t("Còn " + days + " ngày", days + " days left")}
                </small>
              </span>
              <svg
                role="img"
                aria-label={t("Đáy", "Low") + " · " + short(lo)}
                viewBox="0 0 110 44"
              >
                <path
                  d={"M2 " + y(0) + " H108"}
                  stroke="var(--muted)"
                  strokeDasharray="3 3"
                />
                <polyline
                  points={values.map((val, i) => [5 + i * 4, y(val)].join(",")).join(" ")}
                  fill="none"
                  stroke="var(--line)"
                  strokeWidth="2"
                />
                <circle
                  cx={5 + values.indexOf(lo) * 4}
                  cy={y(lo)}
                  r="3"
                  fill="var(--red)"
                />
              </svg>
              <div style={{ display: "grid", gap: 4 }}>
                <span
                  className={`cc-chip cc-mono ${ml.healthScore >= 70 ? "cc-chip-det" : ml.healthScore >= 50 ? "cc-chip-gold" : "cc-chip-red"}`}
                  style={{ width: "fit-content" }}
                >
                  Health {ml.healthScore}/100
                </span>
                {ml.anomalyFlag && (
                  <small
                    style={{ color: "var(--ai)", display: "flex", alignItems: "center", gap: 4 }}
                  >
                    <TriangleAlert aria-hidden="true" style={{ width: 12, height: 12 }} />
                    {t("Anomaly quá khứ", "Past anomaly")}
                  </small>
                )}
                {sf03.hasHold && (
                  <small style={{ color: "var(--gold)" }}>
                    {t("SF-03: Chờ xác minh", "SF-03: Verify")}
                  </small>
                )}
              </div>
              <strong>{short(need)}</strong>
              <div style={{ display: "grid", gap: 6, justifyItems: "start" }}>
                <span className={`cc-chip ${tone}`}>{state}</span>
                {/* Both entry paths open Forecast first (V3.1 AC08) */}
                <a className="to-file" href={forecastHref}>
                  <FileSearch aria-hidden="true" />
                  {t("Mở hồ sơ", "Open case")}
                </a>
              </div>
            </article>
          );
        })}
        {!visible.length && (
          <p role="status">
            {t("Không tìm thấy hồ sơ phù hợp.", "No matching cases.")}{" "}
            <button
              type="button"
              onClick={() => {
                setQuery("");
                setFilter("all");
              }}
            >
              {t("Xóa bộ lọc", "Clear filters")}
            </button>
          </p>
        )}
      </div>
    </main>
  );
}
