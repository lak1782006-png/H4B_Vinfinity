import { useCopy } from "../../lib/language";
import { useId, useState } from "react";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { useMoney } from "../../lib/money";
import type { WeeklyCashflowPoint } from "../../api/cashcompassApi";

type Point = Pick<WeeklyCashflowPoint, "tuan" | "so_du_cuoi_vnd">;
type Props = { points: Point[]; buffer: number; compact?: boolean };
export function CashChart({ points, buffer, compact }: Props) {
  const t = useCopy();
  const { amount, short } = useMoney();
  const id = useId().replace(/:/g, "");
  const [count, setCount] = useState(compact ? 13 : 26);
  const data = points.slice(0, count);
  const balances = data.map((d) => d.so_du_cuoi_vnd);
  const [selected, select] = useState<number | null>(null);
  const trough = balances.indexOf(Math.min(...balances));
  const negative = balances.findIndex((n) => n < 0);
  const recovery =
    negative < 0 ? -1 : balances.findIndex((n, i) => i > negative && n >= 0);
  const index = selected ?? trough;
  const [hover, preview] = useState<number | null>(null);
  const probe = hover !== null && hover < count ? hover : null;
  const low = Math.min(...balances, 0),
    high = Math.max(...balances, buffer, 0);
  const unit = Math.max(Math.abs(low), high) >= 1e9 ? 1e9 : 1e6;
  const step = Math.max(1, Math.ceil((high - low) / unit / 4)) * unit;
  const max = Math.max(step, Math.ceil(high / step) * step),
    min = Math.floor(low / step) * step;
  const x = (i: number) => 50 + (i * 484) / (data.length - 1);
  const y = (v: number) => 16 + ((max - v) / (max - min)) * 184;
  const line = balances
    .map((v, i) => (i ? "L" : "M") + x(i) + " " + y(v))
    .join(" ");
  const v = balances[index];
  const p = points[index];
  const ticks = Array.from(
    { length: 1 + (max - min) / step },
    (_, i) => max - i * step,
  );
  return (
    <div className="chart">
      <div className="row charthead">
        <div>
          <b>{t("Số dư cuối tuần", "Closing balance")}</b>
          <small>
            {unit === 1e9
              ? t("Tỷ đồng", "VND billion")
              : t("Triệu đồng", "VND million")}
          </small>
        </div>
        <div
          className="switch"
          role="group"
          aria-label={t("Kỳ hiển thị", "Forecast horizon")}
        >
          {[13, 26].map((n) => (
            <button
              key={n}
              aria-pressed={count === n}
              onClick={() => {
                setCount(n);
                select(null);
              }}
            >
              {n} {t("tuần", "weeks")}
            </button>
          ))}
        </div>
      </div>
      <div className="plot">
        <svg
          viewBox="0 0 554 236"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <defs>
            <linearGradient
              id={id + "area"}
              gradientUnits="userSpaceOnUse"
              x2="0"
              y2="220"
            >
              <stop stopColor="var(--line)" stopOpacity=".23" />
              <stop
                offset={y(0) / 220}
                stopColor="var(--line)"
                stopOpacity=".03"
              />
              <stop
                offset={y(0) / 220}
                stopColor="var(--red)"
                stopOpacity=".03"
              />
              <stop offset="1" stopColor="var(--red)" stopOpacity=".18" />
            </linearGradient>
            <clipPath id={id + "neg"}>
              <rect y={y(0)} width="554" height="220" />
            </clipPath>
          </defs>
          {ticks.map((t) => (
            <g key={t}>
              <text x="35" y={y(t) + 5} textAnchor="end">
                {t / unit}
              </text>
              <path
                d={"M50 " + y(t) + "H534"}
                className={t === 0 ? "zero" : "gridline"}
              />
            </g>
          ))}
          <path
            d={line + " L534 " + y(0) + " H50 Z"}
            fill={"url(#" + id + "area)"}
          />
          <path d={"M50 " + y(buffer) + "H534"} className="buffer" />
          <path className="curve" pathLength={1} d={line} />
          <path
            className="curve negative"
            pathLength={1}
            d={line}
            clipPath={"url(#" + id + "neg)"}
          />
          <path d={"M" + x(index) + " 12V204"} className="cursor" />
          {data.map(
            (d, i) =>
              i % (count === 13 ? 3 : 5) === 0 && (
                <text key={i} x={x(i)} y="229" textAnchor="middle">
                  {t("T", "W")}
                  {d.tuan}
                </text>
              ),
          )}
        </svg>
        <i
          style={{
            left: (x(index) / 554) * 100 + "%",
            top: (y(v) / 236) * 100 + "%",
            color: v < 0 ? "var(--red)" : "var(--line)",
          }}
        />
        {!compact && probe !== null && (
          <div
            className="probe"
            aria-hidden="true"
            style={{ left: (x(probe) / 554) * 100 + "%" }}
          >
            <span
              style={{ top: (y(balances[probe]) / (236 * 0.88)) * 100 + "%" }}
            />
            <b
              style={{
                left: probe < count / 3 ? 0 : "auto",
                right: probe > (count * 2) / 3 ? 0 : "auto",
                transform:
                  probe >= count / 3 && probe <= (count * 2) / 3
                    ? "translateX(-50%)"
                    : undefined,
                top: y(balances[probe]) < 95 ? "60%" : "4%",
              }}
            >
              {t("Tuần ", "Week ")}
              {probe + 1} · {short(balances[probe])}
              <small>
                {t("So với dự phòng", "vs buffer")}{" "}
                {short(balances[probe] - buffer)}
              </small>
            </b>
          </div>
        )}
        <input
          onPointerMove={
            compact
              ? undefined
              : (e) => {
                  if (e.pointerType !== "mouse") return;
                  const r = e.currentTarget.getBoundingClientRect();
                  preview(
                    Math.round(
                      Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) *
                        (count - 1),
                    ),
                  );
                }
          }
          onPointerLeave={() => preview(null)}
          onKeyDown={() => preview(null)}
          type="range"
          aria-label={t("Chọn tuần", "Choose week")}
          min="1"
          max={count}
          value={index + 1}
          aria-valuetext={t("Tuần ", "Week ") + p.tuan + ", " + amount(v)}
          onChange={(e) => select(+e.target.value - 1)}
        />
      </div>
      <div className="legend">
        <span>{t("Số dư", "Balance")}</span>
        <span>{t("Âm", "Negative")}</span>
        <span>{t("Mức dự phòng", "Safety buffer")}</span>
      </div>
      {!compact && (
        <div className="jumps">
          {[negative, trough, recovery].map((week, i) =>
            week < 0 ? null : (
              <button
                key={i}
                aria-pressed={week === index}
                onClick={() => select(week)}
              >
                {
                  [
                    t("Bắt đầu âm", "First deficit"),
                    t("Thấp nhất", "Lowest"),
                    t("Hết âm", "Back to zero or above"),
                  ][i]
                }{" "}
                · {t("T", "W")}
                {week + 1}
              </button>
            ),
          )}
        </div>
      )}
      <div className="row reading">
        <button
          className="icon"
          aria-label={t("Tuần trước", "Previous week")}
          disabled={!index}
          onClick={() => select(index - 1)}
        >
          <ArrowLeft />
        </button>
        <div aria-live="polite">
          {t("Tuần", "Week")} {p.tuan} ·{" "}
          <strong className={v < 0 ? "loss" : ""} title={amount(v)}>
            {compact ? short(v) : amount(v)}
          </strong>
        </div>
        <button
          className="icon"
          aria-label={t("Tuần sau", "Next week")}
          disabled={index === data.length - 1}
          onClick={() => select(index + 1)}
        >
          <ArrowRight />
        </button>
      </div>
      {!compact && "thu_ky_vong_vnd" in p && (
        <Flows data={data as WeeklyCashflowPoint[]} index={index} />
      )}
    </div>
  );
}

function Flows({
  data,
  index,
}: {
  data: WeeklyCashflowPoint[];
  index: number;
}) {
  const t = useCopy();
  const { amount } = useMoney();
  const w = data[index];
  const opening = (d: WeeklyCashflowPoint) =>
    d.so_du_cuoi_vnd - d.thu_ky_vong_vnd + d.chi_ky_vong_vnd;
  return (
    <>
      <div className="figures">
        {[
          [t("Đầu tuần", "Opening"), opening(w)],
          [t("Thu dự kiến", "Inflows"), w.thu_ky_vong_vnd],
          [t("Chi dự kiến", "Outflows"), w.chi_ky_vong_vnd],
        ].map(([k, a]) => (
          <div key={k}>
            {k}
            <b>{amount(Number(a))}</b>
          </div>
        ))}
      </div>
      <details>
        <summary>
          {t("Bảng dòng tiền", "Cash flow table")} · {data.length}{" "}
          {t("tuần", "weeks")}
        </summary>
        <div className="scroll" tabIndex={0}>
          <table>
            <caption>
              {t(
                "Đơn vị đồng · Số dư cuối = đầu tuần + thu − chi",
                "VND · Closing balance = opening balance + inflows − outflows",
              )}
            </caption>
            <thead>
              <tr>
                {[
                  t("Tuần", "Week"),
                  t("Đầu tuần", "Opening"),
                  t("Thu", "In"),
                  t("Chi", "Out"),
                  t("Cuối tuần", "Closing"),
                ].map((t) => (
                  <th key={t}>{t}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.map((d) => (
                <tr
                  key={d.tuan}
                  aria-current={d.tuan === w.tuan ? "true" : undefined}
                >
                  <th>{d.tuan}</th>
                  {[
                    opening(d),
                    d.thu_ky_vong_vnd,
                    d.chi_ky_vong_vnd,
                    d.so_du_cuoi_vnd,
                  ].map((n, i) => (
                    <td key={i} className={n < 0 ? "loss" : ""}>
                      {amount(n)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
