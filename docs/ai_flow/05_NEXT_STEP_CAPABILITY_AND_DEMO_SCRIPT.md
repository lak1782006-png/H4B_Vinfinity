# 05 — Định vị Capability: *Decision-Robust Advisory — Beyond Prediction, Towards Action*

> **Mục đích tài liệu:** Tài liệu tham chiếu độc lập phục vụ **BA (`30%`)**, **Slide `#1` (Project Overview)** và **Video Demo `#11` (3–5 phút)** cho CashCompass (Hack4Biz 2026 Round 2 · Topic 1 · Team VINfinity).
> Không chỉnh sửa `docs/PLAN.md`, `docs/PROGRESS.md`, hay `docs/DECISIONS.md` (tuân thủ Command-Gated Updates).

---

## 1. Phân biệt rõ *Capability* vs *Feature*

- **Capability (Khả năng cốt lõi):** **Decision-Robust Advisory — Beyond Prediction, Towards Action**.
  Thay vì dừng lại ở một con số dự đoán kiểu "hộp đen" (ví dụ kiểu *"86% đậu"* dễ tạo ảo giác chính xác khi thực tế biến động hoặc gặp ràng buộc tài chính), CashCompass chuyển trọng tâm sang **hỗ trợ ra quyết định bền vững trước sai số dự báo** — luôn trả lời rõ **bước tiếp theo khả thi, an toàn và có thể kiểm chứng** cho cả nhánh đạt lẫn nhánh chưa đạt / không nên vay.
- **Features (Các chức năng cụ thể hiện thực hóa Capability này):**
  1. **Thẻ Next-Step Playbook tất định (`src/agent/next_steps.py`):** Chuyển từng outcome trong 7 outcomes của Engine thành cấu trúc chuẩn: **Kết quả → Căn cứ → Hành động ưu tiên → Phương án dự phòng → Điều kiện đánh giá lại**, phân quyền riêng cho `RM/Checker` vs `SME` (qua `mask_sme_decision`, khóa hoàn toàn trước phê duyệt).
  2. **So sánh kịch bản What-If (`POST /api/v1/cases/{sme_id}/what-if`):** Cho phép kiểm thử biến động AR trễ, sốc mùa vụ doanh thu, gia hạn AP từng hóa đơn (`bill_id`/`invoice_id`), hoặc góp vốn chủ trước khi trình duyệt.
  3. **Gắn nhãn *Satisficing* minh bạch (không thêm optimizer mới):** Phân biệt rõ phương án **tối ưu chi phí** (kết quả R-18 MILP) với phương án **dự phòng / đủ dùng** (`secondary_product` / `vpbank_alternative`) dựa trên các lựa chọn đã đạt điều kiện Phụ lục A và SLA.
  4. **Đòn bẩy phi tín dụng & Lý do loại trừ rõ ràng:** Với nhánh âm (`NOT_ELIGIBLE`, `DO_NOT_BORROW_STRUCTURAL`) hoặc thiếu hụt một phần (`PARTIAL_PLUS_OWNER`), hệ thống không dừng ở câu từ chối mà tóm tắt tiêu chí chưa đạt (`rejected_reasons_summary`) và hướng dẫn kiểm tra đòn bẩy phi tín dụng.

---

## 2. Kịch bản Demo 4 Ca Đã Kiểm Chứng (Số liệu từ `README.md`)

> Tất cả số liệu dưới đây lấy trực tiếp từ `GET /api/v1/cases/{sme_id}/analyze?role=rm` và `POST /api/v1/cases/{sme_id}/what-if` trên `working_capital.sqlite` (`reference_date = 2026-12-03`).

| Ca Demo | Bối cảnh & Ràng buộc | Điều xảy ra khi lệch / vướng | Bước tiếp theo (Next Step) cho Con người |
| :--- | :--- | :--- | :--- |
| **`SME1338`** *(Hero Story — HKD, Khẩn `2d`)* | Nhu cầu `368,000,000` VND, `need_date = 2026-12-05` (`2d`), gói `P-VPB-OD-HDDT` (`lead 2d`, `20.4%`, chi phí ước tính `4,730,564` VND), Health `73.6`. | Khi Checker xử lý ngày `2026-12-04`, `review_date + 2d > 2026-12-05` → **khóa cứng `HTTP 409 SLA Lock` (`AC-08-03`)**, không có override bypass. | Chạy **What-If giãn 1 hóa đơn AP** (`bill_id: "AP-SME1338-0037", supplier_extension_days: 15`) → nhu cầu giảm còn `352,000,000` VND và `need_date` lùi sang `2026-12-20`. **Next Step:** RM xác minh nhà cung cấp có thực sự đồng ý giãn hạn trước khi trình lại Checker. *(Kịch bản chỉ là giả định cho tới khi được xác minh.)* |
| **`SME1091`** *(VPBank-Only, CIC 2)* | Nhu cầu `4,035,000,000` VND, W4 / hồi phục W11, `need_date = 2026-12-19` (`16d`), `FINANCE` (`P-VPB-FACT`, `4d`, `13.7%`, `97,923,370` VND), Health `66.1`. | Chạy **What-If trễ thu AR `+2 tuần`** (`ar_delay_weeks: 2`) → nhu cầu tăng lên `8,001,000,000` VND, `need_date = 2026-12-03`, khuyến nghị lật từ **`FINANCE` → `PARTIAL_PLUS_OWNER`**. | **Next Step:** Kiểm tra năng lực góp vốn thực tế của chủ doanh nghiệp, xem xét giãn thanh toán NCC và đối chiếu chứng từ bổ sung trước khi trình lại. |
| **`SME0007`** *(Nhánh âm — Lỗ cấu trúc R-19)* | Nhu cầu `3,349,000,000` VND, đáy W26 / `recovery_week = None`, Health `57.0`. | Engine kết luận **`DO_NOT_BORROW_STRUCTURAL`** — vay thêm trong trạng thái chưa có đường hồi phục sẽ tăng gánh nặng nợ. | **Next Step:** Không vay thêm vốn lưu động; tập trung rà soát tái cấu trúc chi phí, cải thiện biên lợi nhuận, thương lượng lại kỳ hạn NCC và đánh giá lại dòng tiền khi có dấu hiệu phục hồi. |
| **`SME0009`** *(So sánh & Mùa vụ — Market Scope, FMCG)* | Nhu cầu `5,306,000,000` VND, W4 / W21, `need_date = 2026-12-25` (`22d`), `FINANCE` (`P-MB-WC`, `10d`, `10.36%`, `229,195,941` VND), phương án dự phòng VPBank `P-VPB-REV` (`break_even 9.77%` **chỉ hiện cho RM**), Health `66.1`. | Chạy **What-If preset mùa vụ ngành** (`revenue_shock_pct: -14.8`) → nhu cầu tăng từ `5,306,000,000` → `7,784,000,000` VND (`FINANCE`). | **Next Step:** RM so sánh phương án chính (`P-MB-WC`) và dự phòng nội bộ (`P-VPB-REV`, ẩn `9.77%` khỏi SME), đối chiếu checklist chứng từ và kiểm tra lại kịch bản mùa vụ trước khi trình Checker. |

### Gợi ý kể chuyện trên Slide `#1` & Video Demo `#11`
- **Thông điệp chính:** *"CashCompass — Beyond Prediction, Towards Action."*
- **Dòng chảy Demo khuyến nghị (`SME1338` làm trung tâm):** *Phương án ban đầu bị khóa SLA `409` → Không bỏ mặc người dùng hay ép override → What-If tìm ra hướng giãn AP khả thi → Next Step rõ ràng: RM xác minh với NCC trước khi trình duyệt.*

---

## 3. Rào chắn Cuộc thi & Các Hạng mục Chủ động Loại trừ (Phase 1 Read-Suggest)

| Hạng mục chủ động KHÔNG làm | Căn cứ tuân thủ |
| :--- | :--- |
| **Không đưa ra % xác suất đậu/rớt kiểu "86%" hay quy đổi PD** | `D-13` & BRD §9.3C: dữ liệu chỉ có 12 tháng lịch sử và 0 nhãn vỡ nợ độc lập `90+ DPD`; cấm train nhãn giả sao chép từ engine. |
| **Không hứa hẹn duyệt vay, không dạy cách "lách" R-19/R-19b/Phụ lục A** | **VPBank Red Line #2** & **Phase 1 Read-Suggest**: Con người quyết định — AI soạn — Người ký. Nhánh âm chỉ nêu tiêu chí chưa đạt để xác minh và đòn bẩy phi tín dụng. |
| **Không để LLM tự bịa số liệu hay giả định khách có vốn góp / NCC đồng ý** | **SoR Honesty** (*"Thiếu dữ liệu thì nói thiếu"*) + `verify_numbers()` + *User Hypothetical Quarantine*. |
| **Không so sánh với "SME tương tự đã được duyệt"** | **VPBank Red Line #4** (Cross-Tenant Isolation / IDOR `HTTP 403`). |
| **Không lộ `break_even_rate_pct` (`9.77%`) hay gói vay cho SME trước khi duyệt** | **Pre-Approval Firewall (`B2`)**, **Monotonic Re-Masking** sau khi rút consent/từ chối và **RAROC Pricing Firewall**. |
| **Không tự động đổi sản phẩm, tự điều chỉnh hạn mức hay tự giải ngân** | **VPBank Red Lines #1–2** & **Law 32/2024 Art. 102(4)** (Maker ≠ Checker). |
| **Không sửa `B(k)`, nới Phụ lục A, thêm outcome thứ 8 hay thêm LLM Agent mới** | **`D-06` (`50/50`, `684/684`)**, **`D-10`** (2 vai trò Advisory/Critic `< 3s`), **`D-13` P0 Invariance** và giữ đồng bộ `#6/#7/#8` trước hạn `23/12`. |

---

## 4. Lộ trình Phase 2 (VPBank Pilot — Ngoài phạm vi Round 2)

1. **Quét điểm lật (*Flip-Point Scan*) tự động dưới đường `CFaR P90`:** Tự động xác định ngưỡng trễ AR hoặc sốc doanh thu khiến khuyến nghị chuyển trạng thái (vd `FINANCE → PARTIAL_PLUS_OWNER`).
2. **Giám sát ngưỡng cảnh báo sau giải ngân (*Post-Disbursement Triggers*):** Theo dõi biến động dòng tiền thực tế qua POS/TK ngân hàng để gợi ý tái đánh giá sớm có sự xác nhận của RM/Checker.
3. **Vòng lặp dữ liệu thật cho Adaptive ML (`D-13` Chế độ 2):** Khi có `≥ 18–36` tháng dữ liệu và `≥ 500` nhãn `90+ DPD` độc lập, kích hoạt cổng Champion–Challenger theo đúng chuẩn calibration, reject inference và kiểm soát PSI drift.
