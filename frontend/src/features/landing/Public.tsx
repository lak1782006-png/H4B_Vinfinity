import { useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  CalendarClock,
  ChartNoAxesCombined,
  Compass,
  Cpu,
  Factory,
  LockKeyhole,
  Moon,
  PackageOpen,
  Scale,
  ShieldCheck,
  Sparkles,
  Sun,
  Truck,
  UserCheck,
  Users,
} from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { CashChart } from "../forecast/CashChart";
import { ML_META, SF03_EVIDENCE, type DemoCaseId } from "../demo/mockAdapter";
import { buffers, series } from "./sample";
import "./Public.css";

export function PublicHeader({
  dark,
  toggle,
  switchLang,
}: {
  dark: boolean;
  toggle: () => void;
  switchLang: () => void;
}) {
  const t = useCopy();
  const route = location.hash;
  const demo = route.startsWith("#/demo");
  const trying = route.startsWith("#/try") || route === "#try";
  const overview = ["", "#/", "#overview", "#stories", "#trust", "#process"].includes(route);
  return (
    <header className="cpTop">
      <div className="cpWidth">
        <a href="#overview" translate="no" className="brand">
          <Compass aria-hidden="true" />
          CashCompass
        </a>
        <nav aria-label={t("Điều hướng chính", "Main navigation")}>
          <a href="#overview" aria-current={overview ? "page" : undefined}>
            {t("Tổng quan", "Overview")}
          </a>
          <a href="#/try" aria-current={trying ? "page" : undefined}>
            {t("Tự trải nghiệm", "Try it")}
          </a>
        </nav>
        <div className="cpTools">
          <button
            onClick={switchLang}
            aria-label={t("Switch to English", "Chuyển sang tiếng Việt")}
          >
            {t("EN", "VI")}
          </button>
          <button
            onClick={toggle}
            aria-label={dark ? t("Bật nền sáng", "Light mode") : t("Bật nền tối", "Dark mode")}
          >
            {dark ? <Sun aria-hidden="true" /> : <Moon aria-hidden="true" />}
          </button>
          <a
            href="#/demo"
            className="cpPrimary"
            aria-current={demo ? "page" : undefined}
          >
            {t("Xem demo", "Demo")}
          </a>
        </div>
      </div>
    </header>
  );
}

export function Overview() {
  const t = useCopy();
  const { short } = useMoney();
  const [activeIdx, setActiveIdx] = useState(1); // Default SME1091
  const [stepIdx, setStepIdx] = useState(0);

  const cases: {
    id: DemoCaseId;
    icon: typeof PackageOpen;
    title: string;
    question: string;
    desc: string;
    outcomeLabel: string;
    outcomeTone: "det" | "red" | "gold";
  }[] = [
    {
      id: "SME0009",
      icon: PackageOpen,
      title: t("Nhập hàng theo đơn mới", "Stocking up for orders"),
      question: t(
        "Cần trả nhà cung cấp trước khi thu tiền bán hàng. Chọn nguồn vốn nào?",
        "The supplier is due before sales arrive. Which funding options fit?",
      ),
      desc: t(
        "So sánh nhiều phương án thị trường kèm đối chứng VPBank Alternative (P-VPB-REV) và hành động không vay.",
        "Compare market alternatives alongside a VPBank benchmark (P-VPB-REV) and non-credit levers.",
      ),
      outcomeLabel: t("FINANCE · Có đối chứng", "FINANCE · Benchmarked"),
      outcomeTone: "det",
    },
    {
      id: "SME1091",
      icon: Factory,
      title: t("Khách hàng trả chậm", "Late customer payments"),
      question: t(
        "Một hóa đơn trễ 14 ngày khác gì khi tất cả khách hàng đều trả chậm?",
        "How does one late invoice compare with every receipt arriving two weeks late?",
      ),
      desc: t(
        "Hóa đơn lớn AR-SME1091-0061 trị giá 5,519 tỷ đồng. Mô phỏng What-If tách rõ 1 hóa đơn (4,035 tỷ) với toàn bộ khoản thu (8,001 tỷ).",
        "Major invoice AR-SME1091-0061 (VND 5.519bn). What-If contrasts one invoice (4.035bn) versus all receipts (8.001bn).",
      ),
      outcomeLabel: t("FINANCE · Bao thanh toán", "FINANCE · Factoring"),
      outcomeTone: "det",
    },
    {
      id: "SME0007",
      icon: Truck,
      title: t("Chi phí vượt lợi nhuận gộp", "Persistent operating losses"),
      question: t(
        "Có tài sản thế chấp nhưng tiền vẫn giảm mỗi tháng. Có nên vay thêm?",
        "Cash keeps falling despite available collateral. Would more debt help?",
      ),
      desc: t(
        "Biên gộp 15,24% thấp hơn OpEx 25,14%. Quy tắc R-19 chặn đề xuất vay vì vay thêm làm số dư cuối tuần 26 tệ hơn (−3,077 → −3,250 tỷ).",
        "Gross margin 15.24% trails OpEx 25.14%. Rule R-19 blocks borrowing because debt deepens Week 26 loss (−3.077 → −3.250bn).",
      ),
      outcomeLabel: t("R-19 · Không nên vay", "R-19 · Do not borrow"),
      outcomeTone: "red",
    },
    {
      id: "SME1338",
      icon: CalendarClock,
      title: t("Hóa đơn đến hạn thứ Bảy", "An urgent supplier payment"),
      question: t(
        "Chỉ còn hai ngày để trả tiền hàng, hồ sơ vẫn thiếu. Cần làm gì trước?",
        "With two days to pay and paperwork missing, what comes first?",
      ),
      desc: t(
        "Hộ kinh doanh cần 368 triệu trong 2 ngày. Gia hạn NCC 15 ngày giảm nhu cầu còn 352 triệu; cổng R-19b & khóa SLA AC-08-03 kiểm soát chặt trước phát hành.",
        "Household business needs VND 368m in 2 days. A 15-day extension drops need to 352m; R-19b & AC-08-03 SLA lock enforce safe release.",
      ),
      outcomeLabel: t("R-19b · Chờ xác minh", "R-19b · Verify source"),
      outcomeTone: "gold",
    },
  ];

  const activeCase = cases[activeIdx];
  const values = series[activeCase.id];
  const points = values.map((so_du_cuoi_vnd, i) => ({
    tuan: i + 1,
    so_du_cuoi_vnd,
  }));
  const low = Math.min(...values);
  const firstNeg = values.findIndex((v) => v < 0) + 1;
  const troughWeek = values.indexOf(low) + 1;
  const maxBar = Math.max(0, ...values);
  const barY = (v: number) => 12 + ((maxBar - v) / Math.max(1, maxBar - low)) * 112;
  const ml = ML_META[activeCase.id];
  const sf03 = SF03_EVIDENCE[activeCase.id];

  const stages = [
    {
      code: "BF-01 · BF-02",
      lane: t("Lõi tất định + ML Cold-Start", "Deterministic + Cold-Start ML"),
      laneTone: "det",
      icon: Cpu,
      title: t("Dự báo 26 tuần & sàng lọc sớm", "26-week forecast & triage"),
      body: t(
        "Tách rạch ròi số tiền thiếu thực tế (Factual Deficit) khỏi phần dự phòng an toàn (Safety Buffer). Danh mục sắp xếp theo hạn khẩn cấp và che PII trước khi xem xét.",
        "Separate factual cash deficit from safety buffer. Prioritize cases by urgency with PII masked by default.",
      ),
      meta: [
        t("Cashflow Health Score 0–100 (không CIC/BCTC)", "Cashflow Health Score 0–100 (no CIC/FS)"),
        t("Cờ bất thường quá khứ (median/MAD)", "Past-only anomaly signal (median/MAD)"),
        t("SF-03 tạm giữ khi thiếu chứng từ", "SF-03 holds incomplete evidence"),
      ],
    },
    {
      code: "BF-03 · BF-06",
      lane: t("Mô phỏng & Quy tắc R-01..R-25", "What-If & Policy R-01..R-25"),
      laneTone: "gold",
      icon: Scale,
      title: t("Mô phỏng What-If & so sánh phương án", "What-If & policy evaluation"),
      body: t(
        "Dán ghi chú cuộc gọi RM để AI bóc tách kịch bản What-If (cách ly dữ liệu nhập). Lọc 10 luật Phụ lục A, chọn đúng 1 trong 7 outcomes, chặn lỗ cấu trúc R-19 và so sánh hành động không vay.",
        "Paste RM call notes to extract isolated What-If scenarios. Apply 10 Appendix A rules, 7 outcomes, R-19 structural-loss block, and non-credit levers.",
      ),
      meta: [
        t("Call-Note Parser (cách ly số liệu nhập)", "Call-Note Parser (isolated inputs)"),
        t("Seasonal Preset không ghi đè B(k)", "Seasonal preset never alters B(k)"),
        t("VPBank Alternative (9,77% ẩn với SME)", "VPBank Alternative (pricing RM-only)"),
      ],
    },
    {
      code: "BF-07 · BF-08a/b",
      lane: t("AI Agent 3 chốt an toàn", "3-Gate Safe AI Agent"),
      laneTone: "ai",
      icon: Sparkles,
      title: t("Giải thích Dual-Persona & kiểm chứng số", "Dual-Persona drafting & check"),
      body: t(
        "Mọi câu trả lời AI đều đi qua 3 chốt: BF-08a (che PII + chặn prompt injection), AI Draft (giọng Chủ DN dễ hiểu hoặc Credit Reviewer kỹ thuật), và BF-08b (verify_numbers() khớp 100% engine + Legal RAG).",
        "Every AI reply passes 3 gates: BF-08a (PII mask + injection guard), Dual-Persona Draft, and BF-08b (verify_numbers() + Legal RAG citations).",
      ),
      meta: [
        t("Luật 32/2024 · TT 39/29 · PDPL 91/2025", "Law 32/2024 · Circ. 39/29 · PDPL 91/2025"),
        t("Chặn vượt quyền & hỏi chéo hồ sơ", "Blocks cross-case & prompt injection"),
        t("Fallback tất định khi mất mạng LLM", "Deterministic fallback when LLM offline"),
      ],
    },
    {
      code: "BF-09 · BF-12 · S7",
      lane: t("Maker–Checker & Quyền dữ liệu", "Maker–Checker & Consent"),
      laneTone: "sme",
      icon: LockKeyhole,
      title: t("Kiểm soát 4 mắt & phát hành có điều kiện", "4-eye review & consent release"),
      body: t(
        "Chuyên viên RM đóng băng bản nháp trình Người kiểm soát độc lập (Maker != Checker). Chỉ phát hành khi còn đủ quyền Consent S7, vượt khóa SLA AC-08-03 và có nhật ký nhật ký mô phỏng.",
        "RM freezes a snapshot for an independent Checker (Maker != Checker). Advice releases only with valid S7 consent, SLA AC-08-03 pass, and demo audit log.",
      ),
      meta: [
        t("3 công tắc Consent S7 tách rời", "3 separate S7 consent controls"),
        t("Khóa cứng SLA AC-08-03 (HTTP 409)", "Hard AC-08-03 SLA lock (HTTP 409)"),
        t("Rút quyền khóa ngay lập tức", "Withdrawal locks advice immediately"),
      ],
    },
  ];
  const stage = stages[stepIdx];
  const StageIcon = stage.icon;

  return (
    <main id="overview" className="cpPublic">
      {/* 01 · Hero with Interactive 26-Week Forecast Board (v1 style + Innate floating telemetry) */}
      <section className="cpIntro">
        <div className="cpWidth cpHeroGrid">
          <section className="cpCopy">
            <div className="cc-kicker-row">
              <span className="cc-chip cc-chip-det">
                <i className="cc-dot" />
                {t("Dự báo vốn lưu động · TO-BE v3.2", "Working capital · TO-BE v3.2")}
              </span>
              <span className="cc-chip cc-chip-ai">
                <Sparkles aria-hidden="true" />
                {t("AI có kiểm soát", "AI with verification gates")}
              </span>
            </div>
            <h1>
              {t("Khi nào cần vốn?", "See cash gaps early.")}{" "}
              <span>{t("Có nên vay thêm?", "Know when not to borrow.")}</span>
            </h1>
            <p>
              {t(
                "CashCompass giúp doanh nghiệp nhỏ, hộ kinh doanh và chuyên viên ngân hàng cùng nhìn rõ dòng tiền 26 tuần, mô phỏng rủi ro, đối chiếu phương án không vay và kiểm soát tư vấn trước khi hành động.",
                "CashCompass helps small businesses and banking teams share a clear 26-week forecast, test scenarios, weigh non-credit actions and govern advice before acting.",
              )}
            </p>
            <div className="cpLinks">
              <a href="#/demo" className="cpPrimary">
                {t("Xem demo", "View demo")}
                <ArrowRight aria-hidden="true" />
              </a>
              <a href="#/try">{t("Tự trải nghiệm", "Try it yourself")}</a>
            </div>
            <small>
              {t(
                "Dữ liệu giả lập 03/12/2026 · Chỉ tư vấn, không phải quyết định cấp tín dụng",
                "Synthetic data 03 Dec 2026 · Advisory only, not a credit decision",
              )}
            </small>
          </section>

          <div className="cpBoardWrap">
            <article className="card cpBoard" aria-label={t("Bảng dự báo 26 tuần tương tác", "Interactive 26-week forecast board")}>
              <div className="row source">
                <span>
                  <ChartNoAxesCombined aria-hidden="true" />
                  {activeCase.title}
                </span>
                <span className={`cc-chip cc-chip-${activeCase.outcomeTone}`}>
                  {activeCase.outcomeLabel}
                </span>
              </div>
              <CashChart
                key={activeCase.id}
                points={points}
                buffer={buffers[activeCase.id]}
                compact
              />
              <div className="cpBoardStats" aria-live="polite">
                <div>
                  <small>{t("Tuần đầu âm", "First deficit")}</small>
                  <strong>{t("Tuần ", "Week ")}{firstNeg}</strong>
                </div>
                <div>
                  <small>{t("Đáy 26 tuần", "26-week low")}</small>
                  <strong className="loss">{short(low)}</strong>
                </div>
                <div>
                  <small>{t("Dự phòng an toàn", "Safety buffer")}</small>
                  <strong>{short(buffers[activeCase.id])}</strong>
                </div>
              </div>
            </article>

            {/* Innate-inspired floating telemetry pill */}
            <aside className="cpTelemetry" aria-live="polite">
              <small className="cc-mono">
                {activeCase.id} · {t("TÍN HIỆU AI (COLD-START)", "AI SIGNAL (COLD-START)")}
              </small>
              <div className="cpTelemetryRow">
                <span>{t("Health Score", "Health Score")}</span>
                <b>{ml.healthScore}/100</b>
              </div>
              <div className="cpTelemetryRow">
                <span>{t("Mùa vụ 12 tháng", "12m seasonal")}</span>
                <b>{ml.seasonalPeakDropPct}%</b>
              </div>
              <div className="cpTelemetryStatus">
                {sf03.hasHold
                  ? t("SF-03: Cần kiểm chứng bằng chứng", "SF-03: Evidence check required")
                  : t("SF-03: Sẵn sàng bước BF-09", "SF-03: Ready for BF-09")}
              </div>
            </aside>
          </div>
        </div>

        {/* Synchronized 4-case quick switcher right inside Hero (from v1) */}
        <div
          className="cpWidth cpHeroSwitch"
          role="group"
          aria-label={t("Đổi hồ sơ trên biểu đồ", "Change forecast case")}
        >
          {cases.map(({ id, title, icon: Icon }, i) => (
            <button
              key={id}
              onClick={() => setActiveIdx(i)}
              aria-pressed={activeIdx === i}
            >
              <Icon aria-hidden="true" />
              <span>
                <small className="cc-mono">{id}</small>
                {title}
              </span>
            </button>
          ))}
        </div>
      </section>

      {/* 02 · Why profit ≠ cash + Dual perspective */}
      <section className="cpProcess cpWidth">
        <div>
          <span className="cc-chip cc-chip-det cc-mono">01 · {t("BÀI TOÁN THỰC TẾ", "THE PROBLEM")}</span>
          <h2>{t("Có lãi, vì sao vẫn thiếu tiền?", "Profitable, yet short on cash?")}</h2>
          <p>
            {t(
              "Ngày thu tiền bán hàng và ngày phải trả nhà cung cấp hiếm khi trùng nhau. Khi biên lợi nhuận không bù nổi chi phí (như SME0007), vay thêm thậm chí còn làm doanh nghiệp lỗ sâu hơn.",
              "Sales receipts and supplier payments rarely line up. And when gross margin trails operating costs (like SME0007), borrowing only deepens the shortfall.",
            )}
          </p>
        </div>
        <div className="cpRolesGrid">
          <article className="cpRoleCard">
            <span className="cc-chip cc-chip-sme">
              <Users aria-hidden="true" />
              {t("Chủ doanh nghiệp / HKD", "Business owners / HKD")}
            </span>
            <p>
              {t(
                "Nhìn ngay tuần nào số dư dưới 0, thử dời ngày thu hoặc gia hạn thanh toán và tự quản lý quyền chia sẻ dữ liệu.",
                "Spot the first negative week, test receipt delays or payment extensions, and control your data consent.",
              )}
            </p>
          </article>
          <article className="cpRoleCard">
            <span className="cc-chip cc-chip-gold">
              <UserCheck aria-hidden="true" />
              {t("Chuyên viên RM & Checker", "RM & Independent Checker")}
            </span>
            <p>
              {t(
                "Sàng lọc danh mục theo độ khẩn cấp, đối chiếu 10 luật Phụ lục A, dùng AI bóc tách Call-Note và trình duyệt 4 mắt chặt chẽ.",
                "Triage portfolio urgency, check 10 Appendix A rules, parse call notes with AI and complete 4-eye review.",
              )}
            </p>
          </article>
        </div>
      </section>

      {/* 03 · Interactive 4-stage TO-BE process explorer (v1 depth + Business Flow v3.2) */}
      <section id="process" className="cpSectionTint">
        <div className="cpWidth">
          <div className="cpSectionHead">
            <span className="cc-chip cc-chip-ai cc-mono">02 · {t("KIẾN TRÚC TO-BE v3.2", "TO-BE ARCHITECTURE v3.2")}</span>
            <h2>{t("Cách CashCompass vận hành qua 4 chặng", "How CashCompass works across 4 stages")}</h2>
            <p>
              {t(
                "Lõi tính toán tất định có thể đối chiếu, lớp ML Cold-Start bổ sung tín hiệu cảnh báo, và AI Agent chỉ diễn giải trong 3 chốt kiểm soát.",
                "A deterministic engine enables reproducible calculations, Cold-Start ML adds exploratory context, and the AI Agent explains strictly inside 3 safety gates.",
              )}
            </p>
          </div>
          <div className="cpStageTabs" role="tablist" aria-label={t("Các chặng quy trình", "Process stages")}>
            {stages.map((st, idx) => (
              <button
                key={st.code}
                role="tab"
                aria-selected={idx === stepIdx}
                aria-pressed={idx === stepIdx}
                onClick={() => setStepIdx(idx)}
              >
                <span className="cc-mono">0{idx + 1} · {st.code}</span>
                <strong>{st.title}</strong>
              </button>
            ))}
          </div>
          <div className="cpStagePanel card" role="tabpanel">
            <div className="cpStageBody">
              <div className="cc-kicker-row">
                <span className={`cc-chip cc-chip-${stage.laneTone}`}>
                  <StageIcon aria-hidden="true" />
                  {stage.lane}
                </span>
                <span className="cc-mono cpStageCode">{stage.code}</span>
              </div>
              <h3>{stage.title}</h3>
              <p>{stage.body}</p>
            </div>
            <ul className="cpStageMeta">
              {stage.meta.map((item) => (
                <li key={item}>✓ {item}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* 04 · Four Cashflow Cases with synced bar chart (from v1) */}
      <section id="stories" className="cpStoriesSection cpWidth">
        <div className="cpSectionHead">
          <span className="cc-chip cc-chip-det cc-mono">03 · {t("4 HỒ SƠ GIẢ LẬP", "4 SYNTHETIC CASES")}</span>
          <h2>{t("Bạn đang gặp tình huống nào?", "Which situation sounds familiar?")}</h2>
        </div>
        <div className="cpStorySplit">
          <div role="group" aria-label={t("Chọn tình huống", "Select a case")} className="cpStoryList">
            {cases.map(({ id, title, icon: Icon, outcomeLabel, outcomeTone }, i) => (
              <button
                key={id}
                aria-pressed={i === activeIdx}
                onClick={() => setActiveIdx(i)}
              >
                <Icon aria-hidden="true" />
                <span>
                  <small className="cc-mono">{id}</small>
                  <b>{title}</b>
                </span>
                <em className={`cc-chip cc-chip-${outcomeTone}`}>{outcomeLabel}</em>
              </button>
            ))}
          </div>
          <article className="cpStoryBoard" aria-live="polite">
            <div className="row">
              <small className="cc-mono">
                {activeCase.id} · {t("Dự báo 26 tuần", "26-week forecast")}
              </small>
              <span className="cc-chip cc-chip-det">
                {t("Đáy Tuần ", "Low Week ")}{troughWeek}: {short(low)}
              </span>
            </div>
            <h3>{activeCase.question}</h3>
            <p>{activeCase.desc}</p>
            <svg
              viewBox="0 0 520 142"
              preserveAspectRatio="none"
              className="cpBars"
              aria-hidden="true"
            >
              {values.map((v, i) => (
                <rect
                  key={i}
                  x={i * 20 + 2}
                  y={Math.min(barY(v), barY(0))}
                  width="15"
                  rx="3"
                  height={Math.max(1.5, Math.abs(barY(v) - barY(0)))}
                  fill={
                    i === troughWeek - 1
                      ? "#ff8f9f"
                      : v < 0
                        ? "rgba(255,165,175,0.52)"
                        : "#74e2ab"
                  }
                />
              ))}
              <path d={`M0 ${barY(0)}H520`} stroke="white" opacity=".7" />
            </svg>
            <div className="cpAxis">
              <span>{t("Tuần 1", "Week 1")}</span>
              <span>{t("Tuần 13", "Week 13")}</span>
              <span>{t("Tuần 26", "Week 26")}</span>
            </div>
            <div className="cpStoryActions">
              <a className="cpPrimary" href={`#/demo/${activeCase.id}/intro`}>
                {t("Xem tour tình huống", "Start guided tour")}
                <ArrowRight aria-hidden="true" />
              </a>
              <a className="cpGhostDark" href={`#/owner/${activeCase.id}?tab=cash`}>
                {t("Xem dòng tiền", "View cash flow")}
                <ArrowUpRight aria-hidden="true" />
              </a>
            </div>
          </article>
        </div>
      </section>

      {/* 05 · Trust & Governance */}
      <section id="trust" className="cpTrust">
        <div className="cpWidth">
          <ShieldCheck aria-hidden="true" />
          <div>
            <span className="cc-chip cc-chip-gold cc-mono">04 · {t("QUẢN TRỊ & PHÁP LÝ", "TRUST & GOVERNANCE")}</span>
            <h2>{t("Bạn kiểm soát quyền sử dụng dữ liệu", "You control data access")}</h2>
            <p>
              {t(
                "Hai quyền đồng ý riêng: dữ liệu dòng tiền và tra cứu CIC. Rút quyền sẽ khóa ngay tư vấn và xóa bản nháp. Nội dung chỉ được phát hành sau khi Checker độc lập duyệt, vượt khóa SLA và đối chiếu số liệu.",
                "Two separate consent controls: cash-flow data and CIC inquiry. Withdrawal immediately locks advice and clears drafts. Release requires independent review, SLA compliance and numeric verification.",
              )}
            </p>
          </div>
          <a href="#/demo" className="cpPrimary">
            {t("Xem demo", "View demo")}
            <ArrowRight aria-hidden="true" />
          </a>
        </div>
      </section>
    </main>
  );
}
