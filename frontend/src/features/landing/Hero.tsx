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
  return (
    <main className="hero">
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
            <i /> Dự báo vốn lưu động
          </div>
          <h1>
            Tuần nào <br />
            doanh nghiệp sẽ <br />
            <em>thiếu tiền?</em>
          </h1>
          <p>
            Theo dõi dòng tiền trong 26 tuần, xác định khoản thiếu và chuẩn bị
            trước khi đến hạn thanh toán.
          </p>
          <a className="button primary" href="#/forecast">
            Khám phá dự báo <ArrowRight />
          </a>
          <div className="trust">
            <ShieldCheck /> Trải nghiệm với 4 hồ sơ giả lập
          </div>
        </section>
        <article className="card preview">
          <div className="row source">
            <span>
              <ChartNoAxesCombined /> Dòng tiền mẫu
            </span>
            <small>SME1091</small>
          </div>
          <CashChart points={points} buffer={buffer} compact />
          <div className="alert">
            <CircleAlert />
            <div>
              <b>Tuần 3 bắt đầu âm</b>
              <small>Số dư thấp nhất vào tuần 4</small>
            </div>
          </div>
        </article>
      </div>
      <div className="wrap guide">
        <div>
          <CalendarDays />
          <span>01</span>
          <b>Xác định tuần thiếu</b>
        </div>
        <div>
          <ChartNoAxesCombined />
          <span>02</span>
          <b>Đo mức thiếu hụt</b>
        </div>
        <div>
          <ShieldCheck />
          <span>03</span>
          <b>Tách khoản dự phòng</b>
        </div>
      </div>
    </main>
  );
}
