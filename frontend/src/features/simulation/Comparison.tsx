import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";

type Props = {
  base: number[];
  next: number[];
  baseNeed: number;
  need: number;
  outside: number;
};
export function Comparison({ base, next, baseNeed, need, outside }: Props) {
  const t = useCopy(),
    { amount, short } = useMoney();
  const lo = Math.min(0, ...base, ...next),
    hi = Math.max(0, ...base, ...next);
  const x = (i: number) => 12 + i * 20;
  const y = (n: number) => 12 + (150 * (hi - n)) / (hi - lo || 1);
  const line = (data: number[]) =>
    data.map((v, i) => x(i) + "," + y(v)).join(" ");
  const min = Math.min(...next),
    trough = next.indexOf(min);
  const delta = need - baseNeed;
  const first = next.findIndex((n) => n < 0);
  return (
    <article
      className="sim-result"
      aria-label={t("So sánh 26 tuần", "26-week comparison")}
    >
      <div className="sim-metrics" aria-live="polite">
        <div>
          {t("Nhu cầu gốc", "Base need")}
          <strong title={amount(baseNeed)}>{short(baseNeed)}</strong>
        </div>
        <div>
          {t("Sau điều chỉnh", "Adjusted need")}
          <strong data-testid="adjusted" title={amount(need)}>
            {short(need)}
          </strong>
        </div>
        <div>
          {t("Chênh lệch", "Difference")}
          <strong className={delta > 0 ? "loss" : ""} title={amount(delta)}>
            {delta > 0 ? "+" : ""}
            {short(delta)}
          </strong>
        </div>
      </div>
      <div className="sim-chart-title">
        <b>{t("Số dư cuối tuần", "Closing balance")}</b>
        <small>VND · {t("26 tuần", "26 weeks")}</small>
      </div>
      <svg
        className="sim-chart"
        viewBox="0 0 524 177"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <rect
          x="12"
          y={y(0)}
          width="500"
          height={162 - y(0)}
          fill="var(--red)"
          opacity=".05"
        />
        {[0, 5, 10, 15, 20, 25].map((i) => (
          <path
            key={i}
            d={"M" + x(i) + " 8V166"}
            stroke="var(--border)"
            strokeDasharray="3 4"
          />
        ))}
        <path d={"M12 " + y(0) + "H512"} stroke="var(--muted)" opacity=".6" />
        <polyline className="next" points={line(next)} />
        <polyline className="base" points={line(base)} />
        <path
          d={"M" + x(trough) + " 8V166"}
          stroke="var(--red)"
          strokeDasharray="3 3"
        />
        <circle
          cx={x(trough)}
          cy={y(min)}
          r="6"
          fill={min < 0 ? "var(--red)" : "var(--accent)"}
          stroke="var(--surface)"
          strokeWidth="2"
        />
      </svg>
      <div className="sim-axis">
        {[1, 6, 11, 16, 21, 26].map((i) => (
          <span key={i}>
            {t("T", "W")}
            {i}
          </span>
        ))}
      </div>
      <div className="sim-key">
        <span>{t("Gốc", "Baseline")}</span>
        <span>{t("Kịch bản", "Scenario")}</span>
        <span>{t("Vùng âm", "Below zero")}</span>
      </div>
      <p className="sim-summary">
        {first < 0
          ? t("Không có tuần âm.", "No negative weeks.")
          : t("Bắt đầu âm ở tuần ", "First shortfall in week ") +
            (first + 1) +
            ". "}{" "}
        {t("Số dư thấp nhất ở tuần ", "Lowest balance in week ")}
        {trough + 1} · <b>{amount(min)}</b>
      </p>
      {outside > 0 && (
        <p>
          {t(
            "Khoản thu chuyển ra sau tuần 26",
            "Receipts moved beyond week 26",
          )}{" "}
          · {amount(outside)}
        </p>
      )}
      <details>
        <summary>{t("Đối chiếu từng tuần", "Compare weekly balances")}</summary>
        <p>
          {t(
            "Nhu cầu vốn đã gồm dự phòng và được làm tròn. Đây không phải đề xuất vay.",
            "Funding need includes the buffer and rounding. This is not a borrowing recommendation.",
          )}
        </p>
        <div className="scroll" tabIndex={0}>
          <table>
            <caption>
              {t("Số dư cuối tuần · đồng", "Weekly closing balance · VND")}
            </caption>
            <thead>
              <tr>
                {[
                  t("Tuần", "Week"),
                  t("Gốc", "Base"),
                  t("Kịch bản", "Scenario"),
                  t("Thay đổi", "Change"),
                ].map((v) => (
                  <th key={v}>{v}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {next.map((v, i) => (
                <tr key={i}>
                  <th>{i + 1}</th>
                  {[base[i], v, v - base[i]].map((n, j) => (
                    <td key={j} className={n < 0 ? "loss" : ""}>
                      {amount(n)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </article>
  );
}
