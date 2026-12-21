import { Hero } from "./Hero";
import { Try } from "../simulation/Try";
import { useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  CalendarClock,
  Truck,
  Store,
  Factory,
  PackageOpen,
  FileSearch,
  UserCheck,
  LockKeyhole,
  ScanEye,
} from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { series } from "./sample";

export type StoryPicker = {
  cases: ReturnType<typeof useStories>;
  active: number;
  pick: (i: number) => void;
};
function Stories({ cases, active, pick }: StoryPicker) {
  const t = useCopy(),
    { short } = useMoney();
  const story = cases[active],
    values = series[story.id];
  const min = Math.min(...values),
    max = Math.max(0, ...values),
    trough = values.indexOf(min);
  const y = (v: number) => 12 + ((max - v) / (max - min)) * 112;
  return (
    <section id="stories" className="chapter wrap">
      <div className="kicker">01 / {t("Hồ sơ giả lập", "Synthetic cases")}</div>
      <h2>{t("Bốn bài toán dòng tiền", "Four cash flow challenges")}</h2>
      <div className="story-layout">
        <div
          role="group"
          aria-label={t("Chọn tình huống", "Select a case")}
          className="choices"
        >
          {cases.map(({ icon: Icon, label, id }, i) => (
            <button
              key={id}
              aria-pressed={i === active}
              onClick={() => pick(i)}
            >
              <Icon />
              <span>
                <small>{id}</small>
                {label}
              </span>
              <ArrowRight />
            </button>
          ))}
        </div>
        <article className="board" aria-live="polite">
          <div key={story.id}>
            <small>
              {story.id} · {t("Dự báo 26 tuần", "26-week forecast")}
            </small>
            <h3>{story.question}</h3>
            <p>{story.desc}</p>
            <svg
              viewBox="0 0 520 142"
              preserveAspectRatio="none"
              className="bars"
              aria-hidden="true"
            >
              {values.map((v, i) => (
                <rect
                  key={i}
                  x={i * 20 + 2}
                  y={Math.min(y(v), y(0))}
                  width="15"
                  rx="3"
                  height={Math.max(1, Math.abs(y(v) - y(0)))}
                  fill={
                    i === trough ? "#ff9f9b" : v < 0 ? "#eeaaa680" : "#74e2ab"
                  }
                />
              ))}
              <path d={"M0 " + y(0) + "H520"} stroke="white" opacity=".65" />
            </svg>
            <div className="axis">
              <span>{t("Tuần 1", "Week 1")}</span>
              <span>{t("Tuần 26", "Week 26")}</span>
            </div>
            <div className="row case-foot">
              <div>
                <small>
                  {t("Số dư thấp nhất · Tuần ", "Lowest balance · Week ")}
                  {trough + 1}
                </small>
                <b>{short(min)} VND</b>
              </div>
              <a className="button" href={"#/forecast/" + story.id}>
                {t("Mở hồ sơ", "Open case")} <ArrowUpRight />
              </a>
            </div>
          </div>
        </article>
      </div>
    </section>
  );
}

function Process() {
  const t = useCopy();
  const [active, pick] = useState(0);
  const stages = [
    [
      t("Phân tích và dự báo", "Analyse and forecast"),
      t(
        "Theo dõi dòng tiền theo tuần. Tách số tiền thực sự thiếu khỏi phần dự phòng.",
        "Follow weekly balances. Distinguish the actual deficit from the safety buffer.",
      ),
      t("Tuần 4 · SME1091", "Week 4 · SME1091"),
      t("3,158 tỷ thiếu hụt", "VND 3.158 bn deficit"),
      t("877,044 triệu dự phòng", "VND 877.044 m buffer"),
    ],
    [
      t("So sánh phương án", "Compare options"),
      t(
        "Bộ quy tắc kiểm tra phạm vi, chi phí, hạn mức và ngày nhận tiền. Luôn xem xét cả cách xử lý không vay.",
        "Rules check scope, costs, limits and timing. Include options that do not require a loan.",
      ),
      t("Cùng một hóa đơn", "One invoice"),
      t("Thu tiền sớm", "Early collection"),
      t("Hoặc bao thanh toán", "Or factoring"),
    ],
    [
      t("Chuẩn bị tư vấn", "Prepare advice"),
      t(
        "Chuyên viên xác minh nguồn trả và chứng từ. AI có thể diễn giải dữ liệu được phép, chuyên viên kiểm tra lại từng con số.",
        "The relationship manager verifies evidence and repayment sources. AI can explain permitted facts. Staff check every figure.",
      ),
      t("Chứng cứ cần đối chiếu", "Evidence to check"),
      t("Khoản thu đã xác nhận", "Confirmed receivable"),
      t("Ngày thu và ngày trả", "Collection and repayment dates"),
    ],
    [
      t("Kiểm tra và phát hành", "Review and release"),
      t(
        "Chuyên viên gửi bản cố định. Người kiểm soát độc lập kiểm tra phiên bản và quyền truy cập trước khi chủ doanh nghiệp xem tư vấn.",
        "The maker submits a frozen version. An independent reviewer checks it and access rights before the owner sees the advice.",
      ),
      t("Điều kiện phát hành", "Release criteria"),
      t("Đúng phiên bản đã duyệt", "Approved revision"),
      t("Quyền đồng ý còn hiệu lực", "Valid consent"),
    ],
  ];
  const icons = [CalendarClock, ScanEye, FileSearch, UserCheck],
    Icon = icons[active],
    stage = stages[active];
  return (
    <section id="process" className="process">
      <div className="wrap chapter">
        <div className="kicker">02 / {t("Cách hoạt động", "How it works")}</div>
        <h2>{t("Từ dự báo đến tư vấn", "From forecast to advice")}</h2>
        <div className="process-grid">
          <div>
            {stages.map(([title], i) => (
              <button
                className="step"
                key={i}
                aria-pressed={active === i}
                onClick={() => pick(i)}
              >
                <small>0{i + 1}</small>
                {title}
                <ArrowRight />
              </button>
            ))}
          </div>
          <div className="proof" aria-live="polite">
            <div className="progress-track" aria-hidden="true">
              {stages.map((_, i) => (
                <i key={i} className={i <= active ? "filled" : ""} />
              ))}
            </div>
            <Icon />
            <small>
              {t("Minh họa quy trình", "Process illustration")} · 0{active + 1}
              /04
            </small>
            <h3>{stage[2]}</h3>
            <p>{stage[1]}</p>
            <div className="tags">
              <span>{stage[3]}</span>
              <span>{stage[4]}</span>
            </div>
            <a
              className="stage-link"
              href={
                [
                  "#/forecast/SME1091",
                  "#/forecast/SME1091/compare",
                  "#/advice/SME1091",
                  "#/owner/SME1091",
                ][active]
              }
            >
              {
                [
                  t("Xem dự báo", "View forecast"),
                  t("So sánh chi phí", "Compare costs"),
                  t("Mở bản nháp", "Open draft"),
                  t("Xem từ phía chủ doanh nghiệp", "View owner portal"),
                ][active]
              }{" "}
              · SME1091 <ArrowUpRight />
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}

function Compare() {
  const t = useCopy();
  const rows = [
    [
      t("Thời điểm", "Timing"),
      t(
        "Đợi đến sát hạn trả mới cộng các khoản chi.",
        "Add up expenses just before the due date.",
      ),
      t(
        "Xem tuần đầu âm, tuần đáy và khi số dư phục hồi.",
        "See the first shortfall, lowest week and recovery.",
      ),
    ],
    [
      t("Chi phí", "Cost"),
      t(
        "So lãi suất dù phí và kỳ hạn khác nhau.",
        "Compare rates despite different terms and fees.",
      ),
      t(
        "Đối chiếu tổng chi phí trên cùng số tiền và thời gian.",
        "Compare total costs for the same amount and duration.",
      ),
    ],
    [
      t("Khả năng trả", "Repayment"),
      t(
        "Dựa nhiều vào giá trị tài sản bảo đảm.",
        "Rely heavily on collateral value.",
      ),
      t(
        "Kiểm tra lỗ kéo dài và nguồn tiền trả nợ cụ thể.",
        "Check for persistent losses and identify repayment sources.",
      ),
    ],
    [
      t("Dữ liệu", "Changes"),
      t(
        "Làm lại bảng tính khi khách đổi ngày trả.",
        "Rebuild the spreadsheet after a payment date changes.",
      ),
      t(
        "Giữ dự báo gốc để so với kịch bản điều chỉnh.",
        "Keep the original forecast for comparison.",
      ),
    ],
    [
      t("Chứng từ", "Documents"),
      t(
        "Đến lúc bàn giao mới phát hiện thiếu giấy tờ.",
        "Discover missing documents at handoff.",
      ),
      t(
        "Liệt kê mục còn thiếu và điều kiện cần xác minh.",
        "List missing items and conditions to verify.",
      ),
    ],
  ];
  return (
    <section className="wrap chapter comparison">
      <div className="kicker">
        03 / {t("So sánh quy trình", "Workflow comparison")}
      </div>
      <h2>
        {t(
          "Điều gì thay đổi với CashCompass?",
          "What changes with CashCompass?",
        )}
      </h2>
      <p>
        {t(
          "So sánh quy trình thủ công minh họa với quy trình đề xuất.",
          "An illustrative manual workflow compared with the proposed process.",
        )}
      </p>
      {rows.map(([title, a, b], i) => (
        <details key={i} open={i === 0}>
          <summary>{title}</summary>
          <div className="pair">
            <p>
              <b>{t("Thủ công", "Manual")}</b>
              {a}
            </p>
            <p>
              <b>CashCompass</b>
              {b}
            </p>
          </div>
        </details>
      ))}
    </section>
  );
}

export function Journey() {
  const cases = useStories();
  const [active, choose] = useState(() => {
    const index = Number(sessionStorage.getItem("cc.story") ?? 1);
    return cases[index] ? index : 1;
  });
  const picker = {
    cases,
    active,
    pick: (i: number) => {
      choose(i);
      sessionStorage.setItem("cc.story", String(i));
    },
  };
  const t = useCopy();
  return (
    <>
      <Hero {...picker} />
      <Try />
      <Stories {...picker} />
      <Process />
      <Compare />
      <section id="trust" className="trust-panel">
        <div className="wrap chapter">
          <div className="kicker">
            04 / {t("Quyền riêng tư và AI", "Privacy and AI")}
          </div>
          <h2>
            {t("Ai kiểm soát nội dung tư vấn?", "Who controls the advice?")}
          </h2>
          <div className="principles">
            <article>
              <LockKeyhole />
              <h3>{t("Chủ doanh nghiệp", "Business owner")}</h3>
              <p>
                {t(
                  "Quy trình yêu cầu sự đồng ý riêng cho dữ liệu khách hàng và tra cứu CIC. Khi rút quyền, nội dung liên quan phải được khóa.",
                  "Customer data and credit checks require separate consent. Withdrawal must block affected content.",
                )}
              </p>
            </article>
            <article>
              <FileSearch />
              <h3>{t("Chuyên viên và AI", "Staff and AI")}</h3>
              <p>
                {t(
                  "Bộ quy tắc tính số tiền. AI hỗ trợ giải thích. Chuyên viên đối chiếu nguồn dữ liệu và có thể tự soạn tư vấn.",
                  "Rules calculate amounts. AI assists with explanations. Staff verify sources and can write the advice themselves.",
                )}
              </p>
            </article>
            <article>
              <UserCheck />
              <h3>{t("Người kiểm soát", "Independent reviewer")}</h3>
              <p>
                {t(
                  "Người kiểm soát duyệt nội dung tư vấn. Ngân hàng quyết định cấp tín dụng. CashCompass không giải ngân.",
                  "The reviewer clears the advice. The bank decides whether to lend. CashCompass does not disburse funds.",
                )}
              </p>
            </article>
          </div>
          <div className="row end">
            <span>
              {t(
                "Khám phá dữ liệu giả lập. Không cần nhập thông tin cá nhân.",
                "Explore synthetic data without sharing personal details.",
              )}
            </span>
            <a className="button" href={"#/forecast/" + cases[active].id}>
              {t("Mở dự báo", "Open forecast")}
              <ArrowRight />
            </a>
          </div>
        </div>
      </section>
    </>
  );
}

export function useStories() {
  const t = useCopy();
  return [
    {
      id: "SME0009",
      icon: PackageOpen,
      label: t("Nhập hàng trước mùa bán", "Seasonal inventory"),
      question: t(
        "Tiền nhập hàng đến hạn trước khi bán được hàng?",
        "What if inventory comes due before sales arrive?",
      ),
      desc: t(
        "Nhà phân phối phải trả tiền hàng ngày 25/12. Hãy nhìn vào tuần 4 và kiểm tra khi nào dòng tiền trở lại dương.",
        "The distributor must pay its supplier on 25 December. Look at week 4, then find when the balance turns positive again.",
      ),
    },
    {
      id: "SME1091",
      icon: Factory,
      label: t("Khách hàng trả chậm", "Late customer payments"),
      question: t(
        "Một hóa đơn trễ hay mọi khoản thu đều trễ?",
        "One late invoice or every receipt delayed?",
      ),
      desc: t(
        "Công ty cơ khí bắt đầu âm tiền ở tuần 3. Hãy phân biệt thời điểm bắt đầu thiếu với tuần cần bù nhiều nhất.",
        "This manufacturer first runs short in week 3. Compare the first week below zero with the week of greatest need.",
      ),
    },
    {
      id: "SME0007",
      icon: Truck,
      label: t("Chi phí vượt lợi nhuận gộp", "Persistent operating losses"),
      question: t(
        "Có tài sản thế chấp thì có nên vay?",
        "Does having collateral make borrowing sensible?",
      ),
      desc: t(
        "Doanh nghiệp vận tải có tài sản bảo đảm nhưng số dư tiếp tục giảm. So sánh tuần 13 và tuần 26 để thấy khoản thiếu kéo dài.",
        "This transport firm has collateral but its balance keeps falling. Compare weeks 13 and 26 to see how long the shortfall lasts.",
      ),
    },
    {
      id: "SME1338",
      icon: Store,
      label: t("Hộ kinh doanh cần vốn gấp", "An urgent supplier bill"),
      question: t(
        "Còn hai ngày để thanh toán, cần kiểm tra gì?",
        "What must be checked with two days left?",
      ),
      desc: t(
        "Hóa đơn đến hạn vào thứ Bảy. Hãy kiểm tra số tiền thiếu ở tuần 1 và thời gian bổ sung hai giấy tờ còn thiếu.",
        "Payment falls on Saturday. Check the week 1 shortfall and how much time remains to supply two missing documents.",
      ),
    },
  ] as const;
}
