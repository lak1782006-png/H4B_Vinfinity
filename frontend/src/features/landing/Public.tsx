import { useContext, useState } from "react";
import {
  ArrowRight, ArrowUpRight, BatteryFull, CalendarClock, Compass, Factory,
  Moon, PackageOpen, ShieldCheck, Signal, Sun, Truck,
} from "lucide-react";
import { Language, useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { buffers, series } from "./sample";
import "./Public.css";

export function PublicHeader({ dark, toggle, switchLang }: {
  dark: boolean;
  toggle: () => void;
  switchLang: () => void;
}) {
  const t = useCopy();
  const route = location.hash;
  const demo = route.startsWith("#/demo");
  const trying = route.startsWith("#/try") || route === "#try";
  const overview = ["", "#overview", "#stories", "#trust", "#process"].includes(route);
  return (
    <header className="cpTop">
      <div className="cpWidth">
        <a href="#overview" translate="no" className="brand">
          <Compass aria-hidden="true" />CashCompass
        </a>
        <nav aria-label={t("Điều hướng chính", "Main navigation")}>
          <a href="#overview" aria-current={overview ? "page" : undefined}>{t("Tổng quan", "Overview")}</a>
          <a href="#/try" aria-current={trying ? "page" : undefined}>{t("Dùng thử", "Try it")}</a>
        </nav>
        <div className="cpTools">
          <button onClick={switchLang} aria-label={t("Switch to English", "Chuyển sang tiếng Việt")}>{t("EN", "VI")}</button>
          <button onClick={toggle} aria-label={dark ? t("Bật nền sáng", "Light theme") : t("Bật nền tối", "Dark theme")}>
            {dark ? <Sun aria-hidden="true" /> : <Moon aria-hidden="true" />}
          </button>
          <a href="#/demo" className="cpPrimary" aria-current={demo ? "page" : undefined}>Demo</a>
        </div>
      </div>
    </header>
  );
}

const data = series.SME1091;
const minBalance = Math.min(...data);
const lowWeek = data.indexOf(minBalance) + 1;
const firstNegative = data.findIndex((n) => n < 0) + 1;
const maxAbs = Math.max(...data.map(Math.abs));
const y = (n: number) => 62 - (n / maxAbs) * 54;
const reserveY = y(buffers.SME1091);

function ForecastPreview() {
  const t = useCopy();
  const en = useContext(Language);
  const { short, amount } = useMoney();
  const [week, setWeek] = useState(lowWeek);
  const balance = data[week - 1];
  const unit = (n: number) => en ? "VND " + short(n) : short(n) + " đồng";
  return (
    <div className="cpPreview">
      <svg className="cpDial" viewBox="-300 -300 600 600" aria-hidden="true" fill="none" stroke="currentColor">
        <circle r="286" strokeDasharray="1 14" strokeWidth="14" />
        <circle r="265" /><circle r="214" /><circle r="155" />
        <path d="M-300 0H300M-212 -212L212 212M212 -212L-212 212" />
        <path d="M-277 93L257 -94L245 -78M257 -94L238 -98" strokeWidth="2" />
      </svg>
      <section className="cpHandset" aria-label={t("Xem trước dòng tiền trên điện thoại", "Mobile cash flow preview")}>
        <div className="cpSignal" aria-hidden="true"><span>9:41</span><i/><Signal/><BatteryFull/></div>
        <div className="cpAccount">
          <b>{t("Dòng tiền của tôi", "My cash flow")}</b>
          <small>{t("Doanh nghiệp cơ khí · Dữ liệu mẫu", "Manufacturer · Sample data")}</small>
          <span>{t("Dự kiến thiếu tiền từ tuần ", "Shortfall starts in week ")}{firstNegative}</span>
          <strong>{unit(-minBalance)}</strong>
          <small>{t("Thiếu hụt lớn nhất tại tuần ", "Largest shortfall in week ")}{lowWeek}</small>
        </div>
        <div className="cpGraph">
          <label htmlFor="cpWeek">{t("Số dư cuối tuần", "Weekly closing balance")}</label>
          <div className="cpKey"><span>{t("Mức dự phòng", "Cash reserve")}</span><span>{t("Mốc 0", "Zero")}</span></div>
          <svg viewBox="0 0 260 124" role="img" aria-label={t(
            "Số dư âm từ tuần 3 đến tuần 10, trở lại dương vào tuần 11. Dùng thanh trượt để xem từng tuần.",
            "Negative in weeks 3 to 10, positive again in week 11. Use the slider to explore each week.",
          )}>
            {data.map((value, i) => (
              <rect key={i} x={i * 10 + 1.5} y={Math.min(62, y(value))} width="7" height={Math.abs(y(value) - 62)}
                rx="2" fill={value < 0 ? "var(--red)" : "var(--accent)"} opacity={i + 1 === week ? 1 : 0.55}/>
            ))}
            <path d="M0 62H260" stroke="var(--ink)"/>
            <line x1="0" x2="260" y1={reserveY} y2={reserveY} stroke="var(--gold)" strokeWidth="1.5" strokeDasharray="4 3"/>
            <circle cx={week * 10 - 5} cy={y(balance)} r="4.5" fill="var(--ink)" stroke="var(--surface)" strokeWidth="2"/>
          </svg>
          <div className="cpReadout">
            <span>{t("Tuần ", "Week ")}{week}/26</span>
            <strong style={{ color: balance < 0 ? "var(--red)" : "var(--accent)" }}>{amount(balance)}</strong>
          </div>
          <input id="cpWeek" name="week" type="range" min="1" max={data.length} value={week}
            aria-valuetext={t("Tuần ", "Week ") + week + ", " + amount(balance)}
            onChange={(event) => setWeek(event.currentTarget.valueAsNumber)} />
          <a href="#/demo/SME1091/intro">{t("Xem tình huống này", "Explore this case")}<ArrowRight aria-hidden="true" /></a>
        </div>
      </section>
    </div>
  );
}

export function Overview() {
  const t = useCopy();
  const cases = [
    { id: "SME0009", icon: PackageOpen, title: t("Nhập hàng trước mùa bán", "Seasonal inventory"),
      question: t("Tiền hàng đến hạn trước khi thu được tiền bán hàng. Chọn nguồn vốn nào?", "The supplier is due before sales arrive. Which funding options fit?") },
    { id: "SME1091", icon: Factory, title: t("Khách hàng trả chậm", "Late customer payments"),
      question: t("Một hóa đơn trễ 14 ngày khác gì khi tất cả khách hàng đều trả chậm?", "How does one late invoice compare with every receipt arriving two weeks late?") },
    { id: "SME0007", icon: Truck, title: t("Chi phí vượt lợi nhuận gộp", "Persistent operating losses"),
      question: t("Có tài sản thế chấp nhưng tiền vẫn giảm mỗi tháng. Có nên vay thêm?", "Cash keeps falling despite available collateral. Would more debt help?") },
    { id: "SME1338", icon: CalendarClock, title: t("Hóa đơn sắp đến hạn", "An urgent supplier payment"),
      question: t("Chỉ còn hai ngày để trả tiền hàng, hồ sơ vẫn thiếu. Cần làm gì trước?", "With two days to pay and paperwork missing, what comes first?") },
  ];
  return (
    <main id="overview" className="cpPublic">
      <div className="cpIntro">
        <div className="cpWidth">
          <section className="cpCopy">
            <h1>{t("Khi nào cần vốn?", "See cash gaps early.")}{" "}<span>{t("Có nên vay thêm?", "Choose your next move.")}</span></h1>
            <p>{t(
              "CashCompass giúp doanh nghiệp nhỏ và hộ kinh doanh dự báo dòng tiền trong 26 tuần, tìm nguyên nhân thiếu hụt và so sánh các cách xử lý trước khi quyết định vay.",
              "CashCompass helps small businesses forecast 26 weeks of cash flow, understand shortfalls and compare options before borrowing.",
            )}</p>
            <div className="cpLinks">
              <a href="#/demo" className="cpPrimary">{t("Xem demo", "View demo")}<ArrowRight aria-hidden="true"/></a>
              <a href="#/try">{t("Tự trải nghiệm", "Try it yourself")}</a>
            </div>
            <small>{t("Dữ liệu giả lập · Không cần đăng ký", "Sample data · No sign-up required")}</small>
          </section>
          <ForecastPreview />
        </div>
      </div>
      <section id="process" className="cpProcess cpWidth">
        <div>
          <h2>{t("Có lãi, vì sao vẫn thiếu tiền?", "Profitable, yet short on cash?")}</h2>
          <p>{t("Ngày thu tiền và ngày phải trả thường lệch nhau. Dự báo theo tuần giúp bạn thấy khoảng thiếu đó đủ sớm để hành động.",
            "Sales receipts and supplier payments rarely line up. A weekly forecast reveals the gap while you still have time to act.")}</p>
        </div>
        <div>
          <h3>{t("Chủ doanh nghiệp", "For business owners")}</h3>
          <p>{t("Xem tuần nào số dư xuống dưới 0. Thử dời ngày thu tiền, thương lượng lại hạn trả hoặc bổ sung vốn để so sánh kết quả.",
            "Find the first week below zero. Test delayed receipts, revised payment terms or additional funds and compare outcomes.")}</p>
          <h3>{t("Chuyên viên ngân hàng", "For banking teams")}</h3>
          <p>{t("Đối chiếu nguồn trả nợ, chi phí và thời gian giải ngân với các phương án ngoài tín dụng. Khi doanh nghiệp lỗ kéo dài, cần xem lại khả năng trả nợ trước khi đề xuất vay thêm.",
            "Check repayment sources, costs and timing against non-credit options. Persistent losses call for a closer look at repayment capacity before suggesting more debt.")}</p>
        </div>
      </section>
      <section id="stories" className="cpStories cpWidth">
        <h2>{t("Bạn đang gặp tình huống nào?", "Which situation sounds familiar?")}</h2>
        {cases.map(({ id, title, question, icon: Icon }) => (
          <a key={id} href={"#/demo/" + id + "/intro"}>
            <Icon aria-hidden="true"/><b>{title}</b><span>{question}</span><ArrowUpRight aria-hidden="true"/>
          </a>
        ))}
      </section>
      <section id="trust" className="cpTrust">
        <div className="cpWidth">
          <ShieldCheck aria-hidden="true"/>
          <div>
            <h2>{t("Bạn kiểm soát quyền sử dụng dữ liệu", "You control data access")}</h2>
            <p>{t("Bạn có thể cho phép hoặc rút quyền xử lý dữ liệu để tư vấn. Nội dung tư vấn chỉ được gửi sau khi kiểm tra độc lập và khi quyền vẫn còn hiệu lực. Quyết định cấp tín dụng thuộc về ngân hàng.",
              "You can grant or withdraw consent for advisory use. Advice requires independent review and valid consent before release. The bank makes any lending decision.")}</p>
          </div>
          <a href="#/demo" className="cpPrimary">{t("Xem demo", "View demo")}<ArrowRight aria-hidden="true"/></a>
        </div>
      </section>
    </main>
  );
}
