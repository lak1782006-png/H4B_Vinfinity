import {
  ArrowLeft,
  ArrowRight,
  BriefcaseBusiness,
  Factory,
  PackageOpen,
  ShieldCheck,
  Store,
  Truck,
  Users,
} from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { series } from "../landing/sample";
import { ML_META, SF03_EVIDENCE, type DemoCaseId } from "./mockAdapter";
import "./RoleGate.css";

/**
 * Innate-inspired Role Chooser Gate shown at #/demo:
 * "Bạn là" -> [ RM ] (opens #/rm directly) | [ Chủ doanh nghiệp ] (opens 4 demo cases at #/demo/cases)
 */
export function RoleGate() {
  const t = useCopy();
  return (
    <main className="rg-page">
      <div className="rg-backdrop" aria-hidden="true" />
      <section className="rg-card" aria-labelledby="rg-title">
        <a className="rg-back" href="#overview">
          <ArrowLeft aria-hidden="true" />
          {t("Về tổng quan", "Back to overview")}
        </a>
        <div className="rg-head">
          <span className="cc-chip cc-chip-det cc-mono">
            {t("CHẾ ĐỘ DEMO · DỮ LIỆU GIẢ LẬP", "DEMO MODE · SYNTHETIC DATA")}
          </span>
          <h1 id="rg-title">{t("Bạn là", "Who are you?")}</h1>
          <p>
            {t(
              "Chọn vai trò để bắt đầu đúng luồng làm việc của CashCompass. Bạn có thể chuyển đổi lại bất kỳ lúc nào.",
              "Pick a perspective to launch the right CashCompass workflow. You can switch anytime.",
            )}
          </p>
        </div>
        <div className="rg-choices">
          <a href="#/rm" className="rg-option rg-option-rm">
            <span className="rg-icon cc-chip-gold">
              <BriefcaseBusiness aria-hidden="true" />
            </span>
            <h2>RM</h2>
            <p>
              {t(
                "Chuyên viên ngân hàng & Người kiểm soát. Mở thẳng danh mục 4 hồ sơ xếp theo hạn khẩn cấp, AI Health Score, Call-Note Parser và kiểm soát 4 mắt.",
                "Relationship Manager & Reviewer. Open the prioritized portfolio with AI Health Score, Call-Note Parser and 4-eye review.",
              )}
            </p>
            <div className="rg-meta">
              <span className="cc-mono">#/rm</span>
              <span className="rg-cta">
                {t("Mở danh mục RM", "Open RM portfolio")}
                <ArrowRight aria-hidden="true" />
              </span>
            </div>
          </a>

          <a href="#/demo/cases" className="rg-option rg-option-sme">
            <span className="rg-icon cc-chip-sme">
              <Users aria-hidden="true" />
            </span>
            <h2>{t("Chủ doanh nghiệp", "Business owner")}</h2>
            <p>
              {t(
                "SME & Hộ kinh doanh. Khám phá 4 tình huống mẫu có hướng dẫn từng bước (tự động hoặc thủ công) và trải nghiệm cổng tự phục vụ.",
                "SME & Household Business. Walk through 4 guided stories (auto-play or step-by-step) and the self-service owner portal.",
              )}
            </p>
            <div className="rg-meta">
              <span className="cc-mono">#/demo/cases</span>
              <span className="rg-cta">
                {t("Xem 4 tình huống", "Explore 4 stories")}
                <ArrowRight aria-hidden="true" />
              </span>
            </div>
          </a>
        </div>
        <div className="rg-foot">
          <ShieldCheck aria-hidden="true" />
          <span>
            {t(
              "Dữ liệu giả lập · Chỉ tư vấn, không phải quyết định cấp tín dụng · Vai trò mô phỏng trong 1 tab",
              "Synthetic data · Advisory only, not a credit decision · Simulated roles in a single tab",
            )}
          </span>
        </div>
      </section>
    </main>
  );
}

/**
 * Four Demo Cases Gallery (#/demo/cases) — preserves v2's guided story launcher
 * and adds direct entry to Owner self-service portal or switch back to RM.
 */
export function CaseGallery() {
  const t = useCopy();
  const { short } = useMoney();
  const stories: {
    id: DemoCaseId;
    icon: typeof PackageOpen;
    title: string;
    question: string;
    due: string;
    tag: string;
    tone: "det" | "red" | "gold";
  }[] = [
    {
      id: "SME0009",
      icon: PackageOpen,
      title: t("Nhập hàng theo đơn mới", "Stocking up for orders"),
      question: t(
        "Cần trả nhà cung cấp trước khi thu tiền bán hàng. Chọn nguồn vốn nào?",
        "The supplier is due before sales arrive. Which funding options fit?",
      ),
      due: "18/12/2026",
      tag: t("Thị trường · Đối chứng", "Market · Benchmarked"),
      tone: "det",
    },
    {
      id: "SME1091",
      icon: Factory,
      title: t("Khách hàng trả chậm", "Late customer payments"),
      question: t(
        "Một hóa đơn trễ 14 ngày khác gì khi tất cả khách đều trả chậm?",
        "How does one late invoice compare with every receipt arriving late?",
      ),
      due: "19/12/2026",
      tag: t("Bao thanh toán · What-If", "Factoring · What-If"),
      tone: "det",
    },
    {
      id: "SME0007",
      icon: Truck,
      title: t("Chi phí vượt lợi nhuận gộp", "Persistent operating losses"),
      question: t(
        "Có tài sản thế chấp nhưng tiền vẫn giảm. Có nên vay thêm?",
        "Cash keeps falling despite collateral. Would more debt help?",
      ),
      due: "10/12/2026",
      tag: t("R-19 · Không nên vay", "R-19 · Do not borrow"),
      tone: "red",
    },
    {
      id: "SME1338",
      icon: Store,
      title: t("Hóa đơn đến hạn thứ Bảy", "Urgent supplier payment"),
      question: t(
        "Chỉ còn hai ngày để trả tiền hàng, hồ sơ thiếu. Cần làm gì trước?",
        "With two days to pay and paperwork missing, what comes first?",
      ),
      due: "05/12/2026",
      tag: t("R-19b · Khóa SLA", "R-19b · SLA lock"),
      tone: "gold",
    },
  ];
  return (
    <main className="wrap rg-gallery">
      <div className="row rg-gallery-head">
        <div>
          <div className="cc-kicker-row">
            <a className="rg-back" href="#/demo">
              <ArrowLeft aria-hidden="true" />
              {t("Đổi vai trò", "Switch role")}
            </a>
            <span className="cc-chip cc-chip-sme">
              {t("Luồng Chủ doanh nghiệp", "Business owner flow")}
            </span>
          </div>
          <h1>{t("Chọn một tình huống", "Choose a situation")}</h1>
          <p>
            {t(
              "Mỗi tình huống chạy 6 bước trực quan (có chế độ tự động ~72 giây hoặc tự đi từng bước).",
              "Each story walks through 6 visual steps (auto-play ~72s or step-by-step).",
            )}
          </p>
        </div>
        <a className="rg-rm-switch" href="#/rm">
          <BriefcaseBusiness aria-hidden="true" />
          {t("Chuyển sang danh mục RM", "Switch to RM portfolio")}
        </a>
      </div>

      <div className="rg-grid">
        {stories.map(({ id, icon: Icon, title, question, due, tag, tone }, idx) => {
          const vals = series[id];
          const lo = Math.min(...vals);
          const hi = Math.max(...vals, 0);
          const y = (v: number) => 6 + ((hi - v) * 60) / Math.max(1, hi - lo);
          return (
            <article key={id} className="rg-case">
              <div className="row">
                <span className="rg-case-id cc-mono">
                  <Icon aria-hidden="true" /> 0{idx + 1} · {id}
                </span>
                <span className={`cc-chip cc-chip-${tone}`}>{tag}</span>
              </div>
              <h2>{title}</h2>
              <p>{question}</p>
              <svg viewBox="0 0 310 72" aria-hidden="true" className="rg-spark">
                <path
                  d={`M5 ${y(0)} H305`}
                  stroke="var(--muted)"
                  strokeDasharray="4 4"
                />
                <polyline
                  points={vals.map((v, k) => `${5 + k * 12},${y(v)}`).join(" ")}
                  stroke="var(--line)"
                  fill="none"
                  strokeWidth="2.5"
                  strokeLinejoin="round"
                />
                <circle
                  cx={5 + vals.indexOf(lo) * 12}
                  cy={y(lo)}
                  r="4"
                  fill="var(--red)"
                />
              </svg>
              <div className="rg-case-stats">
                <span>
                  {t("Đáy", "Low")}: <b className="loss">{short(lo)}</b>
                </span>
                <span>
                  {t("Hạn", "Due")}: <b>{due}</b>
                </span>
                <span>
                  Health: <b>{ML_META[id].healthScore}/100</b>
                </span>
              </div>
              {SF03_EVIDENCE[id].hasHold && (
                <small className="rg-sf03">
                  {t("SF-03: Có lưu ý xác minh chứng từ", "SF-03: Evidence check noted")}
                </small>
              )}
              <div className="rg-case-actions">
                <a className="cpPrimary" href={`#/demo/${id}/intro`}>
                  {t("Bắt đầu hướng dẫn", "Start walkthrough")}
                  <ArrowRight aria-hidden="true" />
                </a>
                <a className="rg-owner-link" href={`#/owner/${id}`}>
                  {t("Mở cổng SME", "Open SME portal")}
                </a>
              </div>
            </article>
          );
        })}
      </div>
    </main>
  );
}
