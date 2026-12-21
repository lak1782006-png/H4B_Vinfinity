import { useContext } from "react";
import { Language, useCopy } from "../../lib/language";
import {
  ArrowUpRight,
  ArrowRight,
  ChartNoAxesCombined,
  ShieldCheck,
} from "lucide-react";
import { CashChart } from "../forecast/CashChart";
import { series, buffers } from "./sample";
import type { StoryPicker } from "./Journey";
import { useMoney } from "../../lib/money";

export function Hero({ active, pick, cases }: StoryPicker) {
  const { short } = useMoney();
  const { id, label } = cases[active];
  const values = series[id];
  const low = Math.min(...values);
  const points = values.map((so_du_cuoi_vnd, i) => ({
    tuan: i + 1,
    so_du_cuoi_vnd,
  }));
  const t = useCopy();
  const en = useContext(Language);
  return (
    <section className="hero" id="overview">
      <svg
        viewBox="0 0 1500 740"
        preserveAspectRatio="none"
        className="waves"
        aria-hidden="true"
      >
        {Array.from({ length: 34 }, (_, i) => (
          <path
            key={i}
            d={
              "M-20 " +
              (570 + i * 8) +
              " Q330 " +
              (350 + i * 12) +
              " 700 " +
              (510 + i * 6) +
              " T1550 " +
              (90 + i * 14)
            }
          />
        ))}
      </svg>
      <div className="wrap split">
        <section>
          <div className="kicker">
            <i /> {t("Dự báo vốn lưu động", "Working capital forecast")}
          </div>
          <h1>
            {en ? (
              <>
                When will your <br /> business <br />
                <em>run short?</em>
              </>
            ) : (
              <>
                Tuần nào <br />
                doanh nghiệp sẽ <br />
                <em>thiếu tiền?</em>
              </>
            )}
          </h1>
          <p>
            {t(
              "Theo dõi dòng tiền trong 26 tuần, xác định khoản thiếu và chuẩn bị trước khi đến hạn thanh toán.",
              "Track 26 weeks of cash flow, measure the gap and plan ahead before bills fall due.",
            )}
          </p>
          <a className="button primary" href={"#/forecast/" + id}>
            {t("Khám phá dự báo", "Explore forecast")} <ArrowRight />
          </a>
          <a className="jump" href="#stories">
            {t("Xem tình huống", "View case")} ↓
          </a>
          <div className="trust">
            <ShieldCheck />{" "}
            {t(
              "Trải nghiệm với 4 hồ sơ giả lập",
              "Explore four synthetic cases",
            )}
          </div>
        </section>
        <article className="card preview">
          <div className="row source">
            <span>
              <ChartNoAxesCombined /> {label}
            </span>
            <a
              href={"#/forecast/" + id}
              aria-label={t("Mở dự báo ", "Open forecast ") + id}
            >
              <small>{id}</small>
              <ArrowUpRight />
            </a>
          </div>
          <CashChart key={id} points={points} buffer={buffers[id]} compact />
          <div className="hero-numbers" aria-live="polite">
            <div>
              {t("Bắt đầu âm", "First deficit")}
              <strong>
                {t("Tuần ", "Week ")}
                {values.findIndex((v) => v < 0) + 1}
              </strong>
            </div>
            <div>
              {t("Đáy 26 tuần", "26-week low")}
              <strong>{short(low)}</strong>
            </div>
            <div>
              {t("Dự phòng", "Buffer")}
              <strong>{short(buffers[id])}</strong>
            </div>
          </div>
        </article>
      </div>
      <div
        className="wrap story-switch"
        role="group"
        aria-label={t("Đổi hồ sơ trên biểu đồ", "Change chart case")}
      >
        {cases.map(({ id: code, label: title, icon: Icon }, i) => (
          <button
            key={code}
            onClick={() => pick(i)}
            aria-pressed={active === i}
          >
            <Icon />
            <span>
              <small>{code}</small>
              {title}
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}
