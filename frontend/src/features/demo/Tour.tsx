import { useEffect, useMemo, useState, type ReactNode } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Pause,
  Play,
  RotateCcw,
} from "lucide-react";
import { useCopy } from "../../lib/language";
import { useMoney } from "../../lib/money";
import { series, buffers } from "../landing/sample";
import { snapshots } from "../simulation/publicData";
import { samples } from "../advice/samples";
import type { SmeCaseId } from "./sessions";
import { readVerifiedSmeAdvice } from "./verifiedAdvice";
import "./Tour.css";

type StepSpec = {
  tab: "cash" | "try" | "files" | "report";
  durationMs: number | null; // null = manual indefinite wait (consent gate) or end stop
  headline: string;
  body: string;
  metricLabel: string;
  metricValue: string;
  metricTone?: "loss" | "default";
};

function useCaseSteps(id: SmeCaseId): { title: string; steps: StepSpec[] } {
  const t = useCopy();
  const { amount } = useMoney();
  const low = Math.min(...series[id]);
  const need = samples[id].need;
  const buf = buffers[id];

  const byCase = useMemo((): Record<SmeCaseId, { title: string; steps: StepSpec[] }> => ({
    SME0009: {
      title: t("Nhập hàng trước mùa bán", "Stocking up for peak season"),
      steps: [
        {
          tab: "cash",
          durationMs: 2000,
          headline: t("Số dư âm từ tuần 4", "Cash turns negative in week 4"),
          body: t(
            "Ngày 25/12/2026, bạn cần tiền để nhập hàng. Xem tuần 4 trên biểu đồ để biết lúc thiếu nhiều nhất.",
            "You need funds on 25 December. Find the largest shortfall in week 4.",
          ),
          metricLabel: t("Thiếu hụt lớn nhất (tuần 4)", "Peak shortfall (week 4)"),
          metricValue: amount(-low),
          metricTone: "loss",
        },
        {
          tab: "cash",
          durationMs: 2500,
          headline: t("Thanh toán tiền hàng trước khi thu tiền bán", "Supplier due before sales arrive"),
          body: t(
            "Tiền mua hàng phải trả ngày 25/12, trong khi tiền bán hàng về sau. Số dư dự kiến âm đến hết tuần 20.",
            "Payment is due on 25 December, before sales arrive. The balance stays negative through week 20.",
          ),
          metricLabel: t("Nhu cầu gốc gồm dự phòng", "Baseline need with buffer"),
          metricValue: amount(need),
        },
        {
          tab: "try",
          durationMs: 2500,
          headline: t("Nếu có thêm vốn tự có thì sao?", "What if you add owner funds?"),
          body: t(
            "Kéo thanh vốn bổ sung rồi đối chiếu nhu cầu mới với nhu cầu gốc.",
            "Move the extra funds slider and compare the new funding need with the original.",
          ),
          metricLabel: t("Dự phòng an toàn", "Safety buffer"),
          metricValue: amount(buf),
        },
        {
          tab: "files",
          durationMs: null,
          headline: t("Chia sẻ dữ liệu để xem vướng mắc", "Share data to inspect blockers"),
          body: t(
            "Đọc mục đích sử dụng dữ liệu để xem vì sao thời hạn cần được đối chiếu.",
            "Review why both permissions are needed before checking the payment schedule.",
          ),
          metricLabel: t("Trạng thái quyền", "Consent gate"),
          metricValue: t("Cần cả hai quyền để tiếp tục", "Both permissions required"),
        },
        {
          tab: "report",
          durationMs: 2500,
          headline: t("Phương án đề xuất cho mùa cao điểm", "Recommended seasonal option"),
          body: t(
            "Hạn thanh toán theo dữ liệu là 25/12/2026 (thứ Sáu). Phương án MB WC (10 ngày giải ngân, 10,36%/năm) đáp ứng 100% nhu cầu kịp hạn.",
            "Supplier payment is due Friday 25 December 2026. MB WC (10-day disbursement, 10.36%/yr) covers 100% of the gap on time.",
          ),
          metricLabel: t("Hạn cần vốn", "Need date"),
          metricValue: "25/12/2026 · P-MB-WC",
        },
        {
          tab: "report",
          durationMs: null,
          headline: t("Xem giải thích AI và quyết định", "Read AI summary and decide"),
          body: t(
            "Đọc phần giải thích ngắn gọn từ AI, sau đó chọn gửi nhu cầu vay mô phỏng hoặc để sau để tham khảo thêm.",
            "Read the plain-language AI explanation, then choose Request financing or Not now.",
          ),
          metricLabel: t("Hành động tiếp theo", "Next step"),
          metricValue: t("Sẵn sàng tham khảo · Không tự duyệt", "Ready · Advisory only"),
        },
      ],
    },
    SME1091: {
      title: t("Khách hàng trả chậm", "Late customer payments"),
      steps: [
        {
          tab: "cash",
          durationMs: 2000,
          headline: t("Số dư âm từ tuần 3", "Cash falls below zero in week 3"),
          body: t(
            "Tuần 4 thiếu nhiều nhất. Khi cộng thêm dự phòng và làm tròn lên, nhu cầu vốn là 4,035 tỷ đồng.",
            "The largest shortfall is in week 4. Adding the buffer and rounding up gives a VND 4,035m funding need.",
          ),
          metricLabel: t("Thiếu hụt lớn nhất", "Peak shortfall"),
          metricValue: amount(-low),
          metricTone: "loss",
        },
        {
          tab: "cash",
          durationMs: 2500,
          headline: t("Khoản thu lớn nằm sau lúc bạn cần tiền", "Large receipt arrives after the trough"),
          body: t(
            "Khoản thu dự kiến về vào tuần 11, sau tuần 4 khi bạn thiếu tiền nhất.",
            "Payment is expected in week 11, well after the largest shortfall in week 4.",
          ),
          metricLabel: t("AR-SME1091-0061 · 11/02/2027", "AR-SME1091-0061 · 11 Feb 2027"),
          metricValue: amount(5519000000),
        },
        {
          tab: "try",
          durationMs: 2500,
          headline: t("Một hóa đơn trễ khác gì tất cả cùng trễ?", "One late invoice vs all receipts late"),
          body: t(
            "Chọn từng phạm vi trễ 14 ngày. So sánh tuần đầu âm tiền và nhu cầu vốn khi chưa thêm vốn tự có.",
            "Compare the two 14-day delays with no extra funds. Check when cash turns negative and how much is needed.",
          ),
          metricLabel: t("Nhu cầu gốc gồm dự phòng", "Baseline need with buffer"),
          metricValue: amount(need),
        },
        {
          tab: "files",
          durationMs: null,
          headline: t("Bạn chọn dữ liệu muốn chia sẻ", "You control data consent"),
          body: t(
            "Xem mục đích của hai quyền trước khi mở tư vấn mẫu cho khoản phải thu.",
            "Review both permissions to see the sample result for this receivable.",
          ),
          metricLabel: t("Trạng thái quyền", "Consent gate"),
          metricValue: t("Chưa cấp đủ hai quyền", "Waiting for manual consent"),
        },
        {
          tab: "report",
          durationMs: 2500,
          headline: t("Bao thanh toán bù đủ khoảng trống gốc", "Factoring covers the baseline gap"),
          body: t(
            "Với bao thanh toán, bạn có thể nhận tiền trước khi khách trả hóa đơn. Mức đáp ứng tính trên dự báo gốc.",
            "Factoring lets you receive funds before your customer pays. Coverage applies to the original forecast.",
          ),
          metricLabel: t("Mức đáp ứng · Bao thanh toán", "Coverage · Factoring"),
          metricValue: amount(need) + " (100%)",
        },
        {
          tab: "report",
          durationMs: null,
          headline: t("Chi phí 97,92 triệu trong 54 ngày", "Cost VND 97.92m over 54 days"),
          body: t(
            "Nếu khách trả muộn, nguồn trả nợ có thể bị ảnh hưởng. Hãy xem chi phí và điều kiện trước khi quyết định.",
            "Late payment could affect repayment. Review the costs and conditions before deciding.",
          ),
          metricLabel: t("Chi phí ước tính (54 ngày)", "Estimated cost (54 days)"),
          metricValue: amount(97923370),
        },
      ],
    },
    SME0007: {
      title: t("Chi phí vượt lợi nhuận gộp", "Costs exceed gross margin"),
      steps: [
        {
          tab: "cash",
          durationMs: 2000,
          headline: t("Âm từ tuần 4, chạm đáy ở tuần 26", "Negative week 4, trough at week 26"),
          body: t(
            "Số dư xuống dưới mức dự phòng từ tuần 2. So sánh 13 và 26 tuần để xem thiếu hụt kéo dài bao lâu.",
            "Cash falls below the buffer in week 2. Compare weeks 13 and 26 to see how long it lasts.",
          ),
          metricLabel: t("Số dư thấp nhất (tuần 26)", "Lowest balance (week 26)"),
          metricValue: amount(low),
          metricTone: "loss",
        },
        {
          tab: "cash",
          durationMs: 2500,
          headline: t("Lãi gộp 15,24% thấp hơn chi phí 25,14%", "15.24% margin trails 25.14% costs"),
          body: t(
            "Cứ 100 đồng doanh thu, lãi gộp chỉ đủ bù một phần chi phí vận hành.",
            "Gross profit covers only part of operating costs.",
          ),
          metricLabel: t("So sánh tỷ lệ", "Margin vs OpEx"),
          metricValue: "15,24% / 25,14%",
          metricTone: "loss",
        },
        {
          tab: "try",
          durationMs: 2500,
          headline: t("Khoản vay có giúp tự trang trải?", "Would a loan make operations sustainable?"),
          body: t(
            "So sánh hai số dư tuần 26 trên điện thoại. Sau khi trả cả gốc lẫn chi phí vay, bạn còn bao nhiêu?",
            "Compare the two balances in week 26. How much remains after repayment and financing costs?",
          ),
          metricLabel: t("Tuần 26 sau vay (mẫu)", "Week 26 post-loan (sample)"),
          metricValue: amount(-3249727940),
          metricTone: "loss",
        },
        {
          tab: "files",
          durationMs: null,
          headline: t("Chia sẻ dữ liệu để xem cách cải thiện", "Share data for recovery steps"),
          body: t(
            "Đọc mục đích của hai quyền trước khi xem cách cải thiện dòng tiền.",
            "Review both permissions before seeing how to improve cash flow.",
          ),
          metricLabel: t("Trạng thái quyền", "Consent gate"),
          metricValue: t("Chưa cấp đủ hai quyền", "Waiting for manual consent"),
        },
        {
          tab: "report",
          durationMs: 2500,
          headline: t("Ưu tiên thu nợ và rà chi phí trước khi vay", "Collect overdue debt and cut costs first"),
          body: t(
            "Ưu tiên thu các khoản nợ quá hạn để giảm áp lực tiền mặt.",
            "Prioritize overdue receivables to ease cash pressure.",
          ),
          metricLabel: t("Công nợ quá hạn cần ưu tiên", "Overdue receivables"),
          metricValue: amount(192864000),
        },
        {
          tab: "report",
          durationMs: null,
          headline: t("Rà giá cước, chi phí và đánh giá lại", "Review pricing, expenses and reassess"),
          body: t(
            "Trong Hồ sơ, đánh dấu việc đã làm. Rà lại giá cước và chi phí trước khi đánh giá dòng tiền lần nữa.",
            "Mark completed actions in Files. Review freight rates and costs before reassessing cash flow.",
          ),
          metricLabel: t("Việc tiếp theo", "Next action"),
          metricValue: t("Rà lại chi phí", "Review costs"),
        },
      ],
    },
    SME1338: {
      title: t("Hóa đơn đến hạn thứ Bảy", "Bill due on Saturday"),
      steps: [
        {
          tab: "cash",
          durationMs: 2000,
          headline: t("Có thể thiếu tiền ngay tuần đầu", "Cash may run short in week 1"),
          body: t(
            "Hóa đơn đến hạn thứ Bảy 05/12/2026. Xem tuần đầu để biết bạn còn thiếu bao nhiêu.",
            "The bill is due Saturday 5 December 2026. Check how much is missing in week 1.",
          ),
          metricLabel: t("Thiếu hụt lớn nhất (tuần 1)", "Peak shortfall (week 1)"),
          metricValue: amount(-low),
          metricTone: "loss",
        },
        {
          tab: "cash",
          durationMs: 2500,
          headline: t("Ngày 03/12, còn 2 ngày để trả 383,94 triệu", "On 3 Dec, 2 days left for 383.94m"),
          body: t(
            "Hóa đơn đến hạn ngày 05/12, còn khoản thu dự kiến đến ngày 28/12 mới về.",
            "The bill is due on 5 December, but payment is only expected on 28 December.",
          ),
          metricLabel: t("AP-SME1338-0037 · 05/12", "AP-SME1338-0037 · 05 Dec"),
          metricValue: amount(383940000),
        },
        {
          tab: "try",
          durationMs: 2500,
          headline: t("Nếu nhà cung cấp lùi hạn 15 ngày thì sao?", "What if supplier extends 15 days?"),
          body: t(
            "Chọn ngày 20/12 trong Kịch bản. Đây là giả định, cần nhà cung cấp đồng ý.",
            "Select 20 December under What-if. The supplier would need to agree.",
          ),
          metricLabel: t("Nhu cầu khi lùi 15 ngày", "Need with 15-day extension"),
          metricValue: amount(352000000),
        },
        {
          tab: "files",
          durationMs: null,
          headline: t("Chia sẻ để kiểm tra khả năng trả nợ", "Share data to check repayment"),
          body: t(
            "Xem mục đích của hai quyền trước khi kiểm tra nguồn trả nợ.",
            "Review the permissions needed to check the repayment source.",
          ),
          metricLabel: t("Trạng thái quyền", "Consent gate"),
          metricValue: t("Chưa cấp đủ hai quyền", "Waiting for manual consent"),
        },
        {
          tab: "report",
          durationMs: 2500,
          headline: t("Thu đủ 51,99 triệu vẫn thiếu 320,74 triệu", "Even with 51.99m, still short 320.74m"),
          body: t(
            "Đây là phần còn thiếu để trả nợ dù thu đủ tiền ngày 28/12, khác với mức thiếu tiền ở tuần 1.",
            "The repayment gap even after collection on 28 December differs from the week 1 cash shortfall.",
          ),
          metricLabel: t("Nguồn trả còn thiếu", "Uncovered repayment"),
          metricValue: amount(320744564),
          metricTone: "loss",
        },
        {
          tab: "report",
          durationMs: null,
          headline: t("Làm rõ nguồn trả trước khi cân nhắc vay", "Verify repayment source before borrowing"),
          body: t(
            "Xác nhận khoản thu và bổ sung giấy đăng ký hộ kinh doanh. Bạn cũng có thể thương lượng lùi hạn thanh toán.",
            "Confirm the incoming payment and provide your household business registration. You can also request an extension.",
          ),
          metricLabel: t("Hành động tiếp theo", "Next step"),
          metricValue: t("Đang khóa · Không thể gửi", "Locked · Cannot submit"),
        },
      ],
    },
  }), [t, amount, low, need, buf]);

  return byCase[id];
}

export function Tour({
  id,
  step,
  hasBothConsents,
  requested = false,
  delay,
  onDelay,
  onResetSme,
  phone,
}: {
  id: SmeCaseId;
  step: number;
  hasBothConsents: boolean;
  requested?: boolean;
  delay: number;
  onDelay: (delay: number) => void;
  onResetSme?: () => void;
  phone: (opts: {
    activeTab: "cash" | "try" | "files" | "report";
    step: number;
    onTabChange: (tab: "cash" | "try" | "files" | "report") => void;
    onInteract: () => void;
  }) => ReactNode;
}) {
  const t = useCopy();
  const { short } = useMoney();
  const { title, steps } = useCaseSteps(id);
  const [compact, setCompact] = useState(true);
  // Render the same gated surface as the owner, including on direct links and withdrawal.
  const record = hasBothConsents ? readVerifiedSmeAdvice(id, true) : null;
  const permitted = hasBothConsents && !!record;
  const clampedStep = Math.min(permitted ? 6 : 4, Math.max(1, step));
  useEffect(() => {
    if (step > 4 && !permitted) {
      window.location.replace(`#/demo/${id}/step/4`);
    }
  }, [id, step, permitted]);
  const spec = steps[clampedStep - 1];
  const [playing, setPlaying] = useState(false);

  const goStep = (next: number) => {
    const safe = Math.min(6, Math.max(1, next));
    window.location.hash = `#/demo/${id}/step/${safe}`;
  };

  const pause = () => setPlaying(false);

  // Stop autoplay only if consent is missing on steps 5-6 (step 4 auto-grants during playback)
  useEffect(() => {
    if (clampedStep >= 5 && !permitted) {
      setPlaying(false);
    }
  }, [clampedStep, permitted]);

  // Autoplay timer: faster cadence (-1.5s/step), auto-clicks Grant consent on step 4, stops at step 6
  useEffect(() => {
    if (!playing) return;
    if (clampedStep === 6 || (clampedStep >= 5 && !permitted)) {
      setPlaying(false);
      return;
    }
    if (clampedStep === 4 && !permitted) {
      const consentTimer = window.setTimeout(() => {
        const btn = Array.from(
          document.querySelectorAll<HTMLButtonElement>(".ct-device .owner button"),
        ).find((b) => /Đồng ý sử dụng dữ liệu|Grant consent/i.test(b.textContent || ""));
        btn?.click();
      }, 700);
      return () => window.clearTimeout(consentTimer);
    }
    const waitMs = Math.min(spec.durationMs ?? 2000, 2300);
    const timer = window.setTimeout(() => {
      const next = clampedStep + 1;
      if (next === 6) {
        setPlaying(false);
      }
      goStep(next);
    }, waitMs);
    const stopOnHide = () => {
      if (document.hidden) setPlaying(false);
    };
    document.addEventListener("visibilitychange", stopOnHide);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", stopOnHide);
    };
  }, [playing, clampedStep, spec.durationMs, permitted, id]);

  // Map manual phone tab clicks to unified step map (pauses autoplay)
  const handleTabChange = (tab: "cash" | "try" | "files" | "report") => {
    pause();
    const mapped =
      tab === "cash" ? 1 : tab === "try" ? 3 : tab === "files" ? 4 : permitted ? 5 : 4;
    goStep(mapped);
  };

  const shock = clampedStep === 3 && id === "SME1091";
  const exitHref = `#/owner/${id}?tab=${spec.tab}`;

  return (
    <main className="ct-page ct-stage">
      <div className="ct-row ct-title">
        <h1>{title}</h1>
        <div className="ct-title-links">
          {onResetSme && (
            <button
              type="button"
              className="ct-reset-inline"
              onClick={() => {
                pause();
                onResetSme();
              }}
            >
              <RotateCcw aria-hidden="true" />
              {t("Đặt lại phiên SME", "Reset SME")}
            </button>
          )}
          <a className="ct-back" href="#/demo/cases" onClick={pause}>
            {t("Đổi tình huống", "Switch story")}
          </a>
        </div>
      </div>

      <div className="ct-layout">
        <div
          className="ct-device"
          onPointerDown={pause}
          onInput={pause}
        >
          {phone({
            activeTab: spec.tab,
            step: clampedStep,
            onTabChange: handleTabChange,
            onInteract: pause,
          })}
        </div>

        <section className={compact ? "ct-panel is-compact" : "ct-panel"} aria-label={t("Hướng dẫn 6 bước", "6-step walkthrough")}>
          <div className="ct-row ct-panel-head">
            <strong>{t("Chủ doanh nghiệp", "Business owner")}</strong>
            <span>
              {t("Bước ", "Step ")}
              {clampedStep}/6
            </span>
          </div>

          <div className="ct-progress" aria-hidden="true">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <i key={i} data-lit={i <= clampedStep} />
            ))}
          </div>

          <div aria-live="polite" aria-atomic="true">
            <h2>{spec.headline}</h2>
            </div>
          <button
            className="ct-guide-toggle"
            type="button"
            aria-controls="ct-guide-extra"
            aria-expanded={!compact}
            onClick={() => { pause(); setCompact(!compact); }}
          >
            {compact ? t("Xem giải thích", "Show explanation") : t("Thu gọn", "Collapse")}
          </button>
          <div className="ct-guide-extra" id="ct-guide-extra">
            <p className="ct-body">
              {clampedStep === 6 && requested
                ? t("Bạn đã gửi nhu cầu mô phỏng. Hãy chờ ngân hàng tiếp nhận.", "Simulated request sent. Await bank intake.")
                : spec.body}
            </p>
          {shock ? (
            <div className="ct-shock" role="group" aria-label={t("So sánh độ trễ 14 ngày", "Compare 14-day delay")}>
              {[2, 5].map((i) => (
                <button
                  type="button"
                  key={i}
                  aria-pressed={delay === i}
                  onClick={() => {
                    pause();
                    onDelay(i);
                  }}
                >
                  {i === 2
                    ? t("Một hóa đơn", "One invoice")
                    : t("Tất cả khoản thu", "All receipts")}{" "}
                  +14 {t("ngày", "days")}
                  <strong>{short(snapshots[i].need)} ₫</strong>
                </button>
              ))}
            </div>
          ) : (
            <div className="ct-fact">
              <span>{spec.metricLabel}</span>
              <strong className={spec.metricTone === "loss" ? "loss" : undefined}>
                {clampedStep === 4 && permitted ? t("Đã cấp đủ hai quyền", "Both permissions granted") : spec.metricValue}
              </strong>
            </div>
          )}

          </div>
          {clampedStep === 4 && (
            <p className="ct-gate-note" role="status">
              {permitted
                ? t("Đã đủ quyền. Chọn Tiếp để xem kết quả.", "Permissions granted. Select Next for the result.")
                : hasBothConsents
                  ? t("Không xác minh được bản mẫu. Hãy kiểm tra lại hồ sơ.", "Sample result could not be verified. Review the file.")
                  : t("Bật cả hai quyền trong Hồ sơ để tiếp tục.", "Enable both permissions in Files to proceed.")}
            </p>
          )}
          <div className="ct-controls">
            <a className="ct-back" href={exitHref} onClick={pause}>
              {t("Thoát", "Exit")}
            </a>
            <div className="ct-tools">
              <button
                type="button"
                disabled={clampedStep <= 1}
                onClick={() => {
                  pause();
                  goStep(clampedStep - 1);
                }}
              >
                <ArrowLeft aria-hidden="true" />
                {t("Lùi", "Back")}
              </button>
              <button
                type="button"
                onClick={() => {
                  if (clampedStep >= 6) {
                    goStep(1);
                    setPlaying(true);
                    return;
                  }
                  setPlaying((p) => !p);
                }}
              >
                {playing ? <Pause aria-hidden="true" /> : <Play aria-hidden="true" />}
                {playing ? t("Tạm dừng", "Pause") : clampedStep >= 6 ? t("Phát lại", "Replay") : t("Phát", "Play")}
              </button>
              <button
                type="button"
                className="ct-fill"
                disabled={clampedStep >= 6 || (clampedStep === 4 && !permitted)}
                onClick={() => {
                  pause();
                  goStep(clampedStep + 1);
                }}
              >
                {t("Tiếp", "Next")}
                <ArrowRight aria-hidden="true" />
              </button>
            </div>
          </div>

          <p className="ct-disclaimer">
            {t(
              "Dữ liệu giả lập · Phát hướng dẫn không tự cấp quyền hay gửi nhu cầu vay.",
              "Synthetic data · Playback never grants consent or submits a financing request.",
            )}
          </p>
        </section>
      </div>
    </main>
  );
}
