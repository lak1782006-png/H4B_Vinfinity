import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  BriefcaseBusiness,
  Factory,
  GitCompareArrows,
  PackageOpen,
  ShieldCheck,
  Store,
  Truck,
  Users,
} from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { series } from "../landing/sample";
import type { SmeCaseId } from "./sessions";
import "./RoleGate.css";

/**
 * Role Chooser Gate shown at #/demo:
 * Two default independent demo experiences + subtle secondary linked Audit flow (Option A, AC23).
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
          <h1 id="rg-title">{t("Bạn muốn thử vai trò nào?", "Who are you?")}</h1>
          <p>
            {t(
              "Hai vai trò có phiên riêng. Đặt lại một phiên sẽ giữ nguyên phiên còn lại.",
              "Pick an independent demo flow to start right away. Resetting one session never affects the other.",
            )}
          </p>
        </div>
        <div className="rg-choices">
          <a href="#/demo/cases" className="rg-option rg-option-sme">
            <span className="rg-icon cc-chip-sme">
              <Users aria-hidden="true" />
            </span>
            <h2>{t("Chủ doanh nghiệp", "Business owner")}</h2>
            <p>
              {t(
                "Chọn một trong bốn tình huống, xem dòng tiền 26 tuần và thử thay đổi ngày thu tiền. Bạn tự quyết định có chia sẻ dữ liệu để xem tư vấn mẫu hay không.",
                "4 twenty-six-week cash-flow stories with an interactive phone and 6-step guide. Verified sample advice unlocks after manual consent.",
              )}
            </p>
            <div className="rg-meta">
              <span className="rg-cta">
                {t("Xem 4 tình huống", "Explore 4 stories")}
                <ArrowRight aria-hidden="true" />
              </span>
            </div>
          </a>

          <a href="#/rm" className="rg-option rg-option-rm">
            <span className="rg-icon cc-chip-gold">
              <BriefcaseBusiness aria-hidden="true" />
            </span>
            <h2>{t("RM & Kiểm soát", "RM & Reviewer")}</h2>
            <p>
              {t(
                "RM kiểm tra dự báo và chứng từ trên hồ sơ mẫu đã chia sẻ. Kiểm soát viên xem xét độc lập trước khi phát hành tư vấn.",
                "Review forecasts and evidence on pre-shared sample cases. An independent reviewer checks the advice before release.",
              )}
            </p>
            <div className="rg-meta">
              <span className="rg-cta">
                {t("Mở danh mục RM", "Open RM portfolio")}
                <ArrowRight aria-hidden="true" />
              </span>
            </div>
          </a>
        </div>

        <div className="rg-linked-row">
          <GitCompareArrows aria-hidden="true" />
          <span>
            {t(
              "Cần chứng minh chuỗi liên thông cùng một hồ sơ qua cả ba vai?",
              "Need to demonstrate the same case across all three roles?",
            )}
          </span>
          <a href="#/linked/advice/SME1091" className="rg-linked-link">
            {t("Demo liên thông (SME → RM → Checker)", "Linked demo (SME → RM → Checker)")}
            <ArrowUpRight aria-hidden="true" />
          </a>
        </div>

        <div className="rg-foot">
          <ShieldCheck aria-hidden="true" />
          <span>
            {t(
              "Dữ liệu giả lập · Chỉ tư vấn, không phải quyết định cấp tín dụng · Tải lại trang sẽ tạo phiên mới",
              "Synthetic data · Advisory only, not a credit decision · Reload starts a fresh session",
            )}
          </span>
        </div>
      </section>
    </main>
  );
}

function CaseSparkline({ id }: { id: SmeCaseId }) {
  const values = series[id];
  const high = Math.max(...values, 0);
  const low = Math.min(...values);
  const span = Math.max(1, high - low);
  const y = (n: number) => 6 + ((high - n) * 40) / span;
  const troughIdx = values.indexOf(low);
  return (
    <svg className="ct-trace" viewBox="0 0 160 52" aria-hidden="true">
      <path
        d={`M5 ${y(0)} H155`}
        stroke="currentColor"
        opacity=".38"
        strokeDasharray="3 4"
      />
      <polyline
        points={values.map((n, i) => `${5 + i * 6},${y(n)}`).join(" ")}
        fill="none"
        stroke="currentColor"
        strokeWidth="2.2"
        strokeLinejoin="round"
        strokeLinecap="round"
      />
      <circle
        cx={5 + troughIdx * 6}
        cy={y(low)}
        r="4"
        fill="var(--red)"
      />
    </svg>
  );
}

/**
 * Single shared V2-inspired 4-card SME Case Gallery (#/demo/cases, #/demo/owner).
 * Each card is a single <a> link (1 Tab stop, whole card clickable) jumping straight to step 1.
 */
export function CaseGallery({
  notice,
  onResetSme,
}: {
  notice?: string;
  onResetSme?: () => void;
}) {
  const t = useCopy();
  const { short } = useMoney();

  const stories: {
    id: SmeCaseId;
    icon: typeof PackageOpen;
    title: string;
    subtitle: string;
  }[] = [
    {
      id: "SME0009",
      icon: PackageOpen,
      title: t("Nhập hàng trước mùa bán", "Stocking up for peak season"),
      subtitle: t(
        "Ngày 25/12 phải trả tiền hàng. Nếu chưa thu được tiền bán hàng thì thiếu bao nhiêu?",
        "Supplier payment due 25 Dec before sales arrive",
      ),
    },
    {
      id: "SME1091",
      icon: Factory,
      title: t("Khách hàng trả chậm", "Late customer payments"),
      subtitle: t(
        "Một hóa đơn trễ 14 ngày hay mọi khách cùng trả chậm?",
        "One invoice 14 days late or all receipts delayed?",
      ),
    },
    {
      id: "SME0007",
      icon: Truck,
      title: t("Chi phí vượt lợi nhuận gộp", "Costs exceed gross margin"),
      subtitle: t(
        "Có tài sản bảo đảm nhưng tiền vẫn giảm. Khoản chi nào cần xem lại?",
        "Cash erodes across 26 weeks despite collateral",
      ),
    },
    {
      id: "SME1338",
      icon: Store,
      title: t("Hóa đơn đến hạn thứ Bảy", "Bill due on Saturday"),
      subtitle: t(
        "Còn 2 ngày để trả 383,94 triệu đồng. Cần xác nhận khoản thu nào trước?",
        "Two days left for VND 383.94m with unconfirmed receipts",
      ),
    },
  ];

  return (
    <main className="ct-page ct-picker">
      {notice && (
        <p className="rg-notice" role="status">
          {notice}
        </p>
      )}
      <h1>
        {t(
          "Doanh nghiệp của bạn đang gặp tình huống nào?",
          "What is happening at your business?",
        )}
      </h1>
      <p className="ct-picker-sub">
        {t(
          "Chọn một câu chuyện để khám phá dòng tiền trong 26 tuần với dữ liệu giả lập.",
          "Pick a story to explore 26 weeks of simulated cash flow.",
        )}
      </p>

      <div className="ct-choices">
        {stories.map(({ id, icon: Icon, title, subtitle }) => {
          const low = Math.min(...series[id]);
          const lowText = short(low);
          return (
            <a key={id} href={`#/demo/${id}/step/1`} className="ct-card">
              <span className="ct-row ct-card-top">
                <Icon aria-hidden="true" className="ct-card-icon" />
                <span className="ct-card-arrow" aria-hidden="true">
                  <ArrowUpRight />
                </span>
              </span>
              <h2>{title}</h2>
              <p>{subtitle}</p>
              <span className="ct-row ct-card-bottom">
                <span>
                  {t("Số dư thấp nhất", "Lowest balance")}
                  <span className="ct-week"> · {t("Tuần", "Week")} {series[id].findIndex(value => value === low) + 1}</span>
                  <strong className="loss">{lowText} ₫</strong>
                </span>
                <CaseSparkline id={id} />
              </span>
            </a>
          );
        })}
      </div>

      <div className="rg-gallery-footer">
        <a href="#/rm" className="rg-secondary-link">
          <BriefcaseBusiness aria-hidden="true" />
          {t("Dành cho ngân hàng · Mở danh mục RM", "For banking staff · Open RM portfolio")}
        </a>
        <a href="#/linked/advice/SME1091" className="rg-secondary-link">
          <GitCompareArrows aria-hidden="true" />
          {t("Demo liên thông", "Linked demo")}
        </a>
        {onResetSme && (
          <button type="button" className="rg-reset-btn" onClick={onResetSme}>
            {t("Đặt lại phiên SME", "Reset SME session")}
          </button>
        )}
      </div>
    </main>
  );
}
