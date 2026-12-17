# 04 — Tối ưu & Khớp nối với bên Business Flow (BA / PM / PO)

> **Mục tiêu:** Đảm bảo những gì bạn code trong `src/` + `backend/` khớp **100%** với câu chuyện nghiệp vụ trong **BRD v2.9**, **Business Flow v3.2** (`5+2 Framework`: `M01–M05`, `L01–L02`, `BF-01..BF-13`), **D04** (`12 UCs / 17 USs / 54 ACs`), `Wireframe.pdf` và `Project Overview.pptx` — tránh cảnh *"BRD nói một kiểu, code chạy một nẻo"* khi Giám khảo chấm chéo.

---

## 1. Bảng Khớp nối Business Flow v3.2 (5+2) ↔ AI Flow & API

| Luồng BF / Cơ chế `5+2` | Hành động Nghiệp vụ (BRD v2.9 & D04) | Tầng xử lý & API tương ứng | Điểm kiểm soát bắt buộc (Compliance) |
| :--- | :--- | :--- | :--- |
| **`BF-01/02` (`M01–M02`, `UC-01/02`)** | Quét danh mục theo độ khẩn, tính `B(k)` 26w, tách Deficit vs Buffer, `CCC`, `DQ06` | `src/core/cashflow.py` (`Layer A`) + `src/ml/` Cold-Start (`Layer B`) → `GET /cases`, `GET /analyze` | Mask tên DN trên portfolio; sắp xếp theo `days_until_need_date`; ML không ghi đè $B(k)$ (tuân thủ `§9.3C`). |
| **`BF-03` (`M02/M05`, `UC-03`)** | What-If tách 1 hóa đơn AR vs toàn bộ, giãn hạn NCC theo lịch thực (`BR-11b`), dán Call-Note | `POST /what-if`, `POST /call-note` | Ghi nhận nợ đẩy quá W26; không tự ghi đè baseline; cách ly số user nhập. |
| **`BF-04/05/06` (`M03–M04`, `UC-04/05/06`)** | Lọc đủ 10 luật A1–A10, xếp hạng `R-14..R-17`, chọn **1 trong 7 outcomes**, chặn lỗ `R-19`, ghép `70–99.9%` (`R-18`), cổng `R-19b` | `src/core/policy.py` → `GET /analyze` (`decision`) | `SME0007` → `DO_NOT_BORROW_STRUCTURAL`; `SME0009` có `VPBank Alternative`; `R-19b` là pre-submit gate (không phải outcome thứ 8). |
| **`BF-07/08a/08b` (`M05/L01`, `UC-07/10/12`)** | Checklist TT 39, Dự thảo PA sử dụng vốn, Hỏi đáp Q&A & giải trình có kiểm chứng | `POST /chat` (`Layer B+C`) | PII-First Masking → quét injection đa lượt → cách ly số user nhập → `verify_numbers()` + trích dẫn Legal RAG (`UC-12`). |
| **`BF-09/10` (`M05/L02`, `UC-08`)** | RM đóng băng snapshot (C1 grants + `verify_numbers()`) trình Checker độc lập | `POST /review/submit`, `POST /review/decide` | `Maker != Checker` (`403`); Reject/Request Changes bắt buộc comment (`409`); khóa SLA `AC-08-03` (`review_date + lead > need_date`, không override bypass); Re-Masking. |
| **`BF-11/12/13` (`M05/L02`, `UC-09/11`)** | Kiểm soát & rút Consent độc lập (`C1/C2`), xem báo cáo sau duyệt & Audit `SHA-256` | `POST /consent`, `GET /report`, `GET /audit` | `role=sme` bị chặn `403` nếu `advice_visible=false`; regrant không mở lại bản duyệt cũ; nối chuỗi `SHA-256`. |

---

## 2. 5 Điểm Cần Thống Nhất với BA / PM / PO (`O-11`)

1. **Chốt Kiến trúc `D-13` (`Cold-Start → Adaptive ML Lifecycle`) & Ngoại lệ `Isolation Forest` (§9.3C):**
   - Đã thay thế phần ML cũ của `D-10` để khớp 100% BRD v2.9 `§9.3C` (xóa mock SHAP/hit-rate, chuyển thành Seasonal Profile Preset + Cashflow Health Score 0–100 + `Isolation Forest` thuần quá khứ). Cần PO xác nhận văn bản cho phép `Isolation Forest` dạng *exploratory* (nếu chưa duyệt thì dùng fallback thống kê `median/MAD`).
2. **Đồng bộ Baseline Codebase (`FastAPI + React` thay cho `Flask e872f77`):**
   - Nhờ BA cập nhật tham chiếu `Flask e872f77` trong BRD v2.9 sang **FastAPI + React/Vite (`H4B_Vinfinity`)** sau khi đối chiếu parity 34 tests & 54 ACs, đồng bộ tên model `gemini-4-hydrogen` (`store=False`) + `gpt-4o-mini` vào BRD §9.5 và Business Case `.xlsx`.
3. **Thống nhất Kịch bản Demo `SME1338` theo `AC-08-03` (Khóa SLA nguyên nghĩa):**
   - Theo D04 `AC-08-03` & BF v3.2 tr.3/14: ở ngày đánh giá `03/12/2026`, `3/12 + 2 ngày giải ngân = 5/12` → **PASS** (`slack = 0`); chỉ khi duyệt vào `04/12` (`4/12 + 2 = 6/12 > 5/12`) mới bị khóa cứng **`HTTP 409`** (không cho override vượt khóa, nhưng vẫn cho Checker Reject/Request Changes hoặc test phương án giãn hạn 15 ngày `20/12`, `N = 352M`).
4. **Quy tắc hiển thị Lãi suất Hòa vốn `9,77%/năm` trên `SME0009`:**
   - Chỉ hiển thị `break_even_rate_pct = 9.77%` ở giao diện nội bộ **`role=rm`**, **tuyệt đối ẩn ở `role=sme`** (kể cả trong text `notes`) để giữ kỷ luật định giá RAROC.
5. **Vệ sinh Bộ Hồ sơ Nộp (`Deliverables`):**
   - Lưu file gốc **#3 `VINfinity_Business Flow` (v3.2)** và **#4 `VINfinity_Use Cases and User Stories` (12 UCs / 17 USs / 54 ACs)** vào `deliverables/`, kiểm tra xóa `deliverables/02_BRD/archive/` (`v2.3`) trước `23/12`.
