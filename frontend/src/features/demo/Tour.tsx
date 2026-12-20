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
          durationMs: 10000,
          headline: t("Tuần 4, số dư xuống âm 4,96 tỷ đồng", "Week 4 drops to −VND 4.96bn"),
          body: t(
            "Tuần 4, số dư có thể xuống âm 4.959.512.000 đ. Ngày cần vốn là 25/12/2026; mức dự phòng được tính riêng.",
            "In week 4, balance drops to −VND 4,959,512,000. Capital is needed on 25 Dec 2026; safety buffer is calculated separately.",
          ),
          metricLabel: t("Thiếu hụt lớn nhất (tuần 4)", "Peak shortfall (week 4)"),
          metricValue: amount(-low),
          metricTone: "loss",
        },
        {
          tab: "cash",
          durationMs: 12000,
          headline: t("Thanh toán tiền hàng trước khi thu tiền bán", "Supplier due before sales arrive"),
          body: t(
            "Xem khoản chi AP-SME0009-0037. Khoảng chờ giữa ngày trả nhà cung cấp và ngày thu tiền tạo ra thiếu hụt.",
            "Check payable AP-SME0009-0037. The gap between paying the supplier and collecting sales creates the shortfall.",
          ),
          metricLabel: t("Nhu cầu gốc gồm dự phòng", "Baseline need with buffer"),
          metricValue: amount(need),
        },
        {
          tab: "try",
          durationMs: 12000,
          headline: t("Nếu có thêm vốn tự có thì sao?", "What if you add owner funds?"),
          body: t(
            "Kéo thanh vốn bổ sung để so sánh hai đường dòng tiền. Thay đổi này chỉ thử nghiệm cục bộ, không sửa tư vấn gốc.",
            "Adjust extra equity to compare both lines. This local simulation never alters baseline advice.",
          ),
          metricLabel: t("Dự phòng an toàn", "Safety buffer"),
          metricValue: amount(buf),
        },
        {
          tab: "files",
          durationMs: null,
          headline: t("Chia sẻ dữ liệu để xem vướng mắc", "Share data to inspect blockers"),
          body: t(
            "Bạn chủ động bật cả hai quyền (dòng tiền và CIC C1). Hệ thống không tự cấp quyền khi phát hướng dẫn.",
            "Manually enable both permissions (cash flow and CIC C1). Playback never grants consent automatically.",
          ),
          metricLabel: t("Trạng thái quyền", "Consent gate"),
          metricValue: t("Cần cả hai quyền để tiếp tục", "Both permissions required"),
        },
        {
          tab: "report",
          durationMs: 12000,
          headline: t("Dữ liệu ghi 25/12, quy tắc cũ kiểm tra 18/12", "Data says 25 Dec; rule checks 18 Dec"),
          body: t(
            "Hai mốc thời hạn chưa thống nhất nên chưa thể phát hành tư vấn phương án kịp hạn.",
            "The two need dates conflict, so timely funding advice cannot be released yet.",
          ),
          metricLabel: t("Cần đối chiếu ngày", "Date conflict"),
          metricValue: "25/12/2026 ↔ 18/12/2026",
          metricTone: "loss",
        },
        {
          tab: "report",
          durationMs: null,
          headline: t("Đối chiếu lịch trả và nguồn hoàn trả", "Verify schedule and repayment source"),
          body: t(
            "Làm rõ ngày trả AP-SME0009-0037 và chứng từ nguồn trả cụ thể trước khi cân nhắc vay. Hiện không có hành động gửi vay.",
            "Clarify AP-SME0009-0037 dates and repayment evidence before borrowing. No loan request is available.",
          ),
          metricLabel: t("Hành động tiếp theo", "Next step"),
          metricValue: t("Chưa phát hành · Đang khóa", "Held · Locked"),
        },
      ],
    },
    SME1091: {
      title: t("Khách hàng trả chậm", "Late customer payments"),
      steps: [
        {
          tab: "cash",
          durationMs: 10000,
          headline: t("Số dư âm từ tuần 3", "Cash falls below zero in week 3"),
          body: t(
            "Số dư âm từ tuần 3. Tuần 4 thiếu 3.157.704.000 đ; cộng dự phòng an toàn thành nhu cầu 4.035 triệu đồng.",
            "Negative from week 3. Week 4 shortfall is VND 3,157,704,000; adding the buffer gives a VND 4,035m need.",
          ),
          metricLabel: t("Thiếu hụt lớn nhất", "Peak shortfall"),
          metricValue: amount(-low),
          metricTone: "loss",
        },
        {
          tab: "cash",
          durationMs: 12000,
          headline: t("Khoản thu lớn nằm sau lúc bạn cần tiền", "Large receipt arrives after the trough"),
          body: t(
            "Hóa đơn AR-SME1091-0061 trị giá 5.519 triệu đồng dự kiến thu ngày 11/02/2027 (tuần 11), sau đáy tuần 4.",
            "Invoice AR-SME1091-0061 (VND 5,519m) is due 11 Feb 2027 (week 11), after the week 4 low.",
          ),
          metricLabel: t("AR-SME1091-0061 · 11/02/2027", "AR-SME1091-0061 · 11 Feb 2027"),
          metricValue: amount(5519000000),
        },
        {
          tab: "try",
          durationMs: 12000,
          headline: t("Một hóa đơn trễ khác gì tất cả cùng trễ?", "One late invoice vs all receipts late"),
          body: t(
            "Chọn phạm vi để so sánh: một hóa đơn trễ 14 ngày giữ nhu cầu 4.035 triệu, còn tất cả cùng trễ tăng lên 8.001 triệu (âm từ tuần 2).",
            "Compare scopes: one invoice 14 days late stays at VND 4,035m, while all receipts late jumps to VND 8,001m (negative week 2).",
          ),
          metricLabel: t("Nhu cầu gốc gồm dự phòng", "Baseline need with buffer"),
          metricValue: amount(need),
        },
        {
          tab: "files",
          durationMs: null,
          headline: t("Bạn chọn dữ liệu muốn chia sẻ", "You control data consent"),
          body: t(
            "Đọc mục đích và tự bật đủ cả hai quyền (dòng tiền và CIC C1) để mở bản tư vấn mẫu đã kiểm chứng.",
            "Review purposes and manually enable both permissions (cash flow and CIC C1) to open verified sample advice.",
          ),
          metricLabel: t("Trạng thái quyền", "Consent gate"),
          metricValue: t("Chờ bạn xác nhận thủ công", "Waiting for manual consent"),
        },
        {
          tab: "report",
          durationMs: 12000,
          headline: t("Bao thanh toán bù đủ khoảng trống gốc", "Factoring covers the baseline gap"),
          body: t(
            "Khoản phải thu AR-SME1091-0061 đã có xác nhận mẫu có thể bù 100% nhu cầu gốc (theo dự báo gốc).",
            "Confirmed AR-SME1091-0061 supports 100% of the baseline need via domestic factoring (baseline forecast).",
          ),
          metricLabel: t("Mức đáp ứng · Bao thanh toán", "Coverage · Factoring"),
          metricValue: amount(need) + " (100%)",
        },
        {
          tab: "report",
          durationMs: null,
          headline: t("Chi phí 97,92 triệu trong 54 ngày", "Cost VND 97.92m over 54 days"),
          body: t(
            "Chi phí dự kiến 97.923.370 đ trong 54 ngày. Nếu khách trả muộn, nguồn trả có thể bị ảnh hưởng. Bạn có thể chủ động gửi nhu cầu qua xác nhận riêng hoặc chỉ tham khảo.",
            "Estimated cost is VND 97,923,370 over 54 days. Late buyer payment impacts repayment. Request financing via separate confirmation or keep for reference.",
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
          durationMs: 10000,
          headline: t("Âm từ tuần 4, chạm đáy ở tuần 26", "Negative week 4, trough at week 26"),
          body: t(
            "Dòng tiền tiếp tục giảm sâu từ tuần 13 sang tuần 26, chạm đáy âm 3.076.525.000 đ.",
            "Cash keeps eroding from week 13 to week 26, reaching −VND 3,076,525,000.",
          ),
          metricLabel: t("Số dư thấp nhất (tuần 26)", "Lowest balance (week 26)"),
          metricValue: amount(low),
          metricTone: "loss",
        },
        {
          tab: "cash",
          durationMs: 12000,
          headline: t("Lãi gộp 15,24% thấp hơn chi phí 25,14%", "15.24% margin trails 25.14% costs"),
          body: t(
            "Biên lợi nhuận gộp không đủ bù chi phí vận hành nên thiếu hụt kéo dài dù có tài sản bảo đảm.",
            "Gross margin cannot cover operating expenses, causing persistent cash erosion despite collateral.",
          ),
          metricLabel: t("So sánh tỷ lệ", "Margin vs OpEx"),
          metricValue: "15,24% vs 25,14%",
          metricTone: "loss",
        },
        {
          tab: "try",
          durationMs: 12000,
          headline: t("Khoản vay có giúp tự trang trải?", "Would a loan make operations sustainable?"),
          body: t(
            "Đối chiếu kết quả sau vay từ dữ liệu mẫu (tách khỏi thanh mô phỏng): cuối kỳ vẫn âm 3.249.727.940 đ.",
            "Compare post-loan sample outcome (separate from slider): week 26 ends at −VND 3,249,727,940.",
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
            "Tự bật hai quyền để xem khuyến nghị không vay đã kiểm chứng.",
            "Manually enable both permissions to open verified non-credit advice.",
          ),
          metricLabel: t("Trạng thái quyền", "Consent gate"),
          metricValue: t("Chờ bạn xác nhận thủ công", "Waiting for manual consent"),
        },
        {
          tab: "report",
          durationMs: 12000,
          headline: t("Ưu tiên thu nợ và rà chi phí trước khi vay", "Collect overdue debt and cut costs first"),
          body: t(
            "Khuyến nghị không vay (R-19). Ưu tiên thu hồi khoản quá hạn 192.864.000 đ trước khi xem xét nguồn vốn.",
            "Do-not-borrow advice (R-19). Prioritize collecting VND 192,864,000 overdue before considering new debt.",
          ),
          metricLabel: t("Công nợ quá hạn cần ưu tiên", "Overdue receivables"),
          metricValue: amount(192864000),
        },
        {
          tab: "report",
          durationMs: null,
          headline: t("Rà giá cước, chi phí và đánh giá lại", "Review pricing, expenses and reassess"),
          body: t(
            "Thực hiện kế hoạch không vay. Không có hành động gửi yêu cầu vay hay thẩm định.",
            "Execute the non-credit recovery plan. Loan requests are blocked.",
          ),
          metricLabel: t("Đề xuất vay", "Loan proposal"),
          metricValue: t("Không áp dụng", "Not applicable"),
        },
      ],
    },
    SME1338: {
      title: t("Hóa đơn đến hạn thứ Bảy", "Bill due on Saturday"),
      steps: [
        {
          tab: "cash",
          durationMs: 10000,
          headline: t("Ngay tuần đầu có thể thiếu 338 triệu", "Short VND 338m in week 1"),
          body: t(
            "Ngay tuần đầu, bạn có thể thiếu 337.999.000 đ. Hạn thanh toán rơi vào thứ Bảy 05/12/2026.",
            "Week 1 drops by VND 337,999,000. Payment falls on Saturday, 05 Dec 2026.",
          ),
          metricLabel: t("Thiếu hụt lớn nhất (tuần 1)", "Peak shortfall (week 1)"),
          metricValue: amount(-low),
          metricTone: "loss",
        },
        {
          tab: "cash",
          durationMs: 12000,
          headline: t("Ngày 03/12, còn 2 ngày để trả 383,94 triệu", "On 3 Dec, 2 days left for 383.94m"),
          body: t(
            "Mở khoản phải trả AP-SME1338-0037 (383.940.000 đ). Quá sát hạn xử lý nếu không có nguồn trả rõ ràng.",
            "Inspect payable AP-SME1338-0037 (VND 383,940,000). Very tight SLA with no buffer days.",
          ),
          metricLabel: t("AP-SME1338-0037 · 05/12", "AP-SME1338-0037 · 05 Dec"),
          metricValue: amount(383940000),
        },
        {
          tab: "try",
          durationMs: 12000,
          headline: t("Nếu nhà cung cấp lùi hạn 15 ngày thì sao?", "What if supplier extends 15 days?"),
          body: t(
            "Thử kịch bản giãn hạn 15 ngày: nhu cầu còn 352 triệu ở tuần 3. Giả định này chưa coi là đã được đồng ý.",
            "Try the 15-day extension scenario: need drops to VND 352m in week 3. Never assumed approved.",
          ),
          metricLabel: t("Nhu cầu khi lùi 15 ngày", "Need with 15-day extension"),
          metricValue: amount(352000000),
        },
        {
          tab: "files",
          durationMs: null,
          headline: t("Chia sẻ để kiểm tra khả năng trả nợ", "Share data to check repayment"),
          body: t(
            "Tự bật hai quyền để xem phần nguồn trả còn thiếu và các vướng mắc chứng từ.",
            "Manually enable both permissions to view uncovered repayment obligations and holds.",
          ),
          metricLabel: t("Trạng thái quyền", "Consent gate"),
          metricValue: t("Chờ bạn xác nhận thủ công", "Waiting for manual consent"),
        },
        {
          tab: "report",
          durationMs: 12000,
          headline: t("Thu đủ 51,99 triệu vẫn thiếu 320,74 triệu", "Even with 51.99m, still short 320.74m"),
          body: t(
            "Nghĩa vụ trả nợ dự kiến 372.730.564 đ. Khoản thu AR-SME1338-0054 ngày 28/12 (51.986.000 đ) chưa xác nhận; kể cả thu đủ vẫn thiếu 320.744.564 đ.",
            "Expected repayment is VND 372,730,564. Unconfirmed AR-SME1338-0054 (VND 51,986,000) still leaves VND 320,744,564 uncovered.",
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
            "Bổ sung ĐK HKD, xác nhận nguồn trả hoặc thương lượng giãn hạn với nhà cung cấp. Hiện khóa gửi yêu cầu.",
            "Provide registration, confirm repayment sources or negotiate an extension. Requesting is locked.",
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
  delay,
  onDelay,
  onResetSme,
  phone,
}: {
  id: SmeCaseId;
  step: number;
  hasBothConsents: boolean;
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
  const clampedStep = Math.min(6, Math.max(1, step));
  const spec = steps[clampedStep - 1];
  const [playing, setPlaying] = useState(false);

  const goStep = (next: number) => {
    const safe = Math.min(6, Math.max(1, next));
    window.location.hash = `#/demo/${id}/step/${safe}`;
  };

  const pause = () => setPlaying(false);

  // Stop autoplay whenever consent is revoked while on steps 5-6 or missing at step 4
  useEffect(() => {
    if (clampedStep === 4 && !hasBothConsents) {
      setPlaying(false);
    }
    if (clampedStep >= 5 && !hasBothConsents) {
      setPlaying(false);
    }
  }, [clampedStep, hasBothConsents]);

  // Autoplay timer strictly uses safe step duration, never auto-grants or auto-submits, stops at step 6
  useEffect(() => {
    if (!playing) return;
    if (clampedStep === 4 || clampedStep === 6 || spec.durationMs === null) {
      setPlaying(false);
      return;
    }
    if (clampedStep === 5 && !hasBothConsents) {
      setPlaying(false);
      return;
    }
    const timer = window.setTimeout(() => {
      const next = clampedStep + 1;
      if (next === 4 && !hasBothConsents) {
        setPlaying(false);
        goStep(4);
        return;
      }
      if (next === 6) {
        setPlaying(false);
      }
      goStep(next);
    }, spec.durationMs);
    const stopOnHide = () => {
      if (document.hidden) setPlaying(false);
    };
    document.addEventListener("visibilitychange", stopOnHide);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", stopOnHide);
    };
  }, [playing, clampedStep, spec.durationMs, hasBothConsents, id]);

  // Map manual phone tab clicks to unified step map (pauses autoplay)
  const handleTabChange = (tab: "cash" | "try" | "files" | "report") => {
    pause();
    const mapped =
      tab === "cash" ? 1 : tab === "try" ? 3 : tab === "files" ? 4 : hasBothConsents ? 5 : 4;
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

        <section className="ct-panel" aria-label={t("Hướng dẫn 6 bước", "6-step walkthrough")}>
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
            <p className="ct-body">{spec.body}</p>
          </div>

          {clampedStep === 4 && !hasBothConsents && (
            <p className="ct-gate-note" role="status">
              {t(
                "Đã tạm dừng tại bước cấp quyền. Tự bật cả hai quyền bên trong mục Hồ sơ rồi bấm Tiếp.",
                "Paused at the consent gate. Enable both permissions in Files, then select Next.",
              )}
            </p>
          )}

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
                {spec.metricValue}
              </strong>
            </div>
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
                disabled={clampedStep === 4 && !hasBothConsents || clampedStep === 6}
                onClick={() => setPlaying((p) => !p)}
              >
                {playing ? <Pause aria-hidden="true" /> : <Play aria-hidden="true" />}
                {playing ? t("Tạm dừng", "Pause") : t("Phát", "Play")}
              </button>
              <button
                type="button"
                className="ct-fill"
                disabled={clampedStep >= 6 || (clampedStep === 4 && !hasBothConsents)}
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
