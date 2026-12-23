import { useState } from "react";
import { ArrowUpRight, RotateCcw } from "lucide-react";
import { useCopy } from "../../lib/language";
import { snapshots } from "./publicData";
import { Comparison } from "./Comparison";
import mobileQr from "../../assets/mobile-qr.png";

export function Try() {
  const t = useCopy();
  const [single, setSingle] = useState(false);
  const [weeks, setWeeks] = useState(2);
  const row = snapshots[(single ? 0 : 3) + weeks];
  return (
    <section id="try" className="wrap simulator try">
      <div className="kicker">
        SME1091 · {t("Dùng thử với dữ liệu mẫu", "Try a sample case")}
      </div>
      <h1>{t("Nếu khách hàng trả chậm?", "What if customers pay late?")}</h1>
      <div className="sim-layout">
        <div className="sim-controls">
          <p>
            {t(
              "Chọn khoản thu và thời gian trễ để xem doanh nghiệp cần bù thêm bao nhiêu tiền.",
              "Choose which payments arrive late and see how the funding gap changes.",
            )}
          </p>
          <fieldset>
            <legend>
              {t("Khoản thu nào bị trễ?", "Which receipts are delayed?")}
            </legend>
            <div className="segments">
              {[true, false].map((v, i) => (
                <button
                  key={i}
                  aria-pressed={single === v}
                  onClick={() => setSingle(v)}
                >
                  {v
                    ? t("Một hóa đơn", "One invoice")
                    : t("Tất cả khoản thu", "All receipts")}
                </button>
              ))}
            </div>
          </fieldset>
          <fieldset>
            <legend>{t("Thời gian trễ", "Payment delay")}</legend>
            <div className="segments">
              {[0, 1, 2].map((n) => (
                <button
                  key={n}
                  aria-pressed={weeks === n}
                  onClick={() => setWeeks(n)}
                >
                  {n * 7} {t("ngày", "days")}
                </button>
              ))}
            </div>
          </fieldset>
          <p className="sim-hint" aria-live="polite">
            {!weeks
              ? t(
                  "Đang xem dự báo gốc. Hai đường trùng nhau.",
                  "Viewing the original forecast. Both lines overlap.",
                )
              : single
                ? t(
                    "Hóa đơn AR-SME1091-0061 dự kiến thu ở tuần 11. Dời khoản này không làm thay đổi đáy tiền mặt ở tuần 4.",
                    "Invoice AR-SME1091-0061 is due in week 11. Delaying it does not change the week 4 low.",
                  )
                : t(
                    "Mọi khoản thu đều lùi ngày, trong khi lịch chi giữ nguyên. Khoản thiếu có thể tăng ngay từ những tuần đầu.",
                    "All receipts move later while bills stay on schedule. The gap can widen in the first weeks.",
                  )}
          </p>
          <div className="sim-actions cc-try-actions">
            <div className="cc-try-btn-stack">
              <a className="button" href={"#/owner/SME1091?tab=try&delay=" + (weeks ? (single ? 0 : 3) + weeks : 0)}>
                {t("Mở trên điện thoại", "Open mobile view")}
                <ArrowUpRight />
              </a>
              <button
                className="clear"
                onClick={() => {
                  setSingle(false);
                  setWeeks(0);
                }}
              >
                <RotateCcw />
                {t("Đặt lại", "Reset")}
              </button>
            </div>
            <div className="cc-try-qr">
              <img src={mobileQr} alt={t("Mã QR mở bản di động", "QR code for mobile view")} />
            </div>
          </div>
        </div>
        <Comparison
          base={snapshots[0].balances}
          next={row.balances}
          baseNeed={snapshots[0].need}
          need={row.need}
          outside={row.outside}
        />
      </div>
    </section>
  );
}

