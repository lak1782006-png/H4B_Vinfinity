import { useState } from "react";
import { ArrowUpRight, Search, CalendarDays, FilePenLine } from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { useStories } from "../landing/Journey";
import { samples } from "../advice/samples";
import type { useSampleSession } from "../advice/Advice";
import { series } from "../landing/sample";

export function Portfolio({
  session,
}: {
  session: ReturnType<typeof useSampleSession>;
}) {
  const t = useCopy(),
    { short } = useMoney();
  const [query, search] = useState(""),
    [filter, select] = useState("all");
  const cases = useStories()
    .map((story) => ({
      ...story,
      ...samples[story.id],
      days:
        (Date.parse(samples[story.id].due.split("/").reverse().join("-")) -
          Date.parse("2026-12-03")) /
        86400000,
    }))
    .sort((a, b) => a.days - b.days);
  const urgent = cases.filter((c) => c.days <= 7);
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
        (filter === "urgent" && c.days <= 7)) &&
      normalize(c.id + " " + c.label).includes(normalize(query.trim())),
  );
  const total = cases.reduce((sum, c) => sum + c.need, 0);
  return (
    <main className="wrap workspace portfolio">
      <div className="row portfolio-title">
        <div>
          <div className="kicker">
            {t("RM · Dữ liệu giả lập", "RM · Sample portfolio")}
          </div>
          <h1>{t("Danh mục khách hàng", "Client portfolio")}</h1>
        </div>
        <span>
          <CalendarDays />
          03/12/2026
        </span>
      </div>
      <div className="portfolio-summary">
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
            onClick={() => {
              select("urgent");
              search("");
            }}
          >
            {t("Xem hồ sơ sắp đến hạn", "Show upcoming cases")} <ArrowUpRight />
          </button>
        </section>
        <section>
          <span>{t("Ưu tiên hôm nay", "First up today")}</span>
          <h2>{cases[0].label}</h2>
          <p>
            {cases[0].id} · {cases[0].due}
          </p>
          <a href={"#/forecast/" + cases[0].id}>
            {t("Mở dự báo", "View forecast")} <ArrowUpRight />
          </a>
        </section>
      </div>
      <div className="portfolio-tools">
        <div role="group" aria-label={t("Lọc hồ sơ", "Filter cases")}>
          {[
            ["all", t("Tất cả", "All")],
            ["urgent", t("Trong 7 ngày", "Within 7 days")],
            ["market", t("Thị trường", "Market")],
            ["vpbank", t("Chỉ VPBank", "VPBank only")],
          ].map(([key, label]) => (
            <button
              key={key}
              aria-pressed={filter === key}
              onClick={() => select(key)}
            >
              {label}
            </button>
          ))}
        </div>
        <label>
          <Search />
          <input
            type="search"
            value={query}
            onChange={(e) => search(e.target.value)}
            aria-label={t("Tìm hồ sơ", "Search cases")}
            placeholder={t("Tìm mã hoặc tình huống", "Search ID or case")}
          />
        </label>
      </div>
      <div className="portfolio-rows">
        <div className="portfolio-row headings">
          <span>{t("Hồ sơ", "Case")}</span>
          <span>{t("Ngày cần vốn", "Need date")} ↑</span>
          <span>{t("Dòng tiền", "Cash flow")}</span>
          <span>{t("Nhu cầu", "Need")}</span>
          <span>{t("Tư vấn", "Advice")}</span>
        </div>
        {visible.map(({ id, label, icon: Icon, due, need, days, scope }) => {
          const values = series[id],
            lo = Math.min(...values),
            hi = Math.max(...values, 0),
            y = (v: number) => 4 + (36 * (hi - v)) / (hi - lo);
          const v = session.states[id]?.versions.at(-1);
          const state =
            v?.status === "withdrawn"
              ? t("Rút quyền", "Withdrawn")
              : v?.released
                ? t("Đã phát hành", "Released")
                : v?.status === "approved"
                  ? t("Chờ phát hành", "Awaiting release")
                  : v?.status === "changes"
                    ? t("Cần sửa", "Revise")
                    : v?.status === "rejected"
                      ? t("Từ chối", "Rejected")
                      : v?.status === "pending"
                        ? t("Chờ duyệt", "In review")
                        : session.drafts[id]?.note
                          ? t("Bản nháp", "Draft")
                          : t("Lập tư vấn", "Prepare");
          return (
            <article className="portfolio-row" key={id}>
              <a className="client" href={"#/forecast/" + id}>
                <Icon />
                <span>
                  {label}
                  <small>
                    {id} ·{" "}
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
                  points={values
                    .map((v, i) => [5 + i * 4, y(v)].join(","))
                    .join(" ")}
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
              <strong>{short(need)}</strong>
              <a className="to-file" href={"#/advice/" + id}>
                <FilePenLine />
                {state}
              </a>
            </article>
          );
        })}
        {!visible.length && (
          <p role="status">
            {t("Không tìm thấy hồ sơ phù hợp.", "No matching cases.")}{" "}
            <button
              onClick={() => {
                search("");
                select("all");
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
