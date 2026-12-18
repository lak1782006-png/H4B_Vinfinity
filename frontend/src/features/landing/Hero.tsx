import { useContext } from "react";
import { Language, useCopy } from "../../lib/language";
import {
  ArrowRight,
  CalendarDays,
  ChartNoAxesCombined,
  ShieldCheck,
  CircleAlert,
} from "lucide-react";
import { CashChart } from "../forecast/CashChart";
import { points, buffer } from "./sample";

export function Hero() {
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
          <a className="button primary" href="#/forecast/SME1091">
            {t("Khám phá dự báo", "Explore forecast")} <ArrowRight />
          </a>
          <a className="jump" href="#stories">
            {t("Xem 4 tình huống", "See all four cases")} ↓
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
              <ChartNoAxesCombined /> {t("Dòng tiền mẫu", "Sample cash flow")}
            </span>
            <small>SME1091</small>
          </div>
          <CashChart points={points} buffer={buffer} compact />
          <div className="alert">
            <CircleAlert />
            <div>
              <b>{t("Tuần 3 bắt đầu âm", "First shortfall in week 3")}</b>
              <small>
                {t("Số dư thấp nhất vào tuần 4", "Lowest balance in week 4")}
              </small>
            </div>
          </div>
        </article>
      </div>
      <div className="wrap guide">
        <div>
          <CalendarDays />
          <span>01</span>
          <b>{t("Xác định tuần thiếu", "Find the first shortfall")}</b>
        </div>
        <div>
          <ChartNoAxesCombined />
          <span>02</span>
          <b>{t("Đo mức thiếu hụt", "Measure the deficit")}</b>
        </div>
        <div>
          <ShieldCheck />
          <span>03</span>
          <b>{t("Tách khoản dự phòng", "Separate the buffer")}</b>
        </div>
      </div>
    </section>
  );
}
