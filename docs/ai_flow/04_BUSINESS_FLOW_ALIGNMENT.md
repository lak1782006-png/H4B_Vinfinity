# 04 — Tối ưu & Khớp nối với bên Business Flow (BA / PM / PO)

> **Mục tiêu:** Đảm bảo những gì bạn code trong `src/` + `backend/` khớp **100%** với câu chuyện nghiệp vụ trong `VINfinity_BRD_v2.4.docx`, `Business Flow.png`, `Wireframe.pdf` và `Project Overview.pptx` — tránh cảnh *"BRD nói một kiểu, code chạy một nẻo"* khi Giám khảo chấm chéo.

---

## 1. Bảng Khớp nối Business Flow (To-Be) ↔ AI Flow & API

| Stage Business Flow | Hành động Nghiệp vụ (BRD v2.4) | Tầng xử lý & API tương ứng | Điểm kiểm soát bắt buộc (Compliance) |
| :--- | :--- | :--- | :--- |
| **Stage 1: Consent & Onboarding** | Khách cấp quyền dữ liệu & CIC tách rời | `POST /consent` (`Layer C`) | Tách **Gate C1** (app) khỏi **Gate C2** (`uy_quyen_cic` trước Stage 6); cho phép rút lại tức thời. |
| **Stage 2: Cashflow & Risk Signal** | Tính thiếu hụt 26 tuần + cảnh báo mùa vụ/HKD | `src/core/` (`Layer A`) + `src/ml/` (`Layer B`) → `GET /analyze` | Tách bạch thâm hụt thực tế vs đệm an toàn; ML chỉ gửi overlay/SHAP/anomaly, **không ghi đè $B(k)$**. |
| **Stage 3: Eligibility & Structuring** | Lọc 10 luật Phụ lục A, chặn lỗ `R-19`, ghép gói `R-18` | `src/core/policy.py` → `GET /analyze` (`decision`) | Ca `SME0007` phải ra `DO_NOT_BORROW_STRUCTURAL`; `SME0009` bắt buộc có thẻ `VPBank Alternative`; HKD `R-19b` gắn cờ. |
| **Stage 4: What-If & AI Advisory** | Mô phỏng kịch bản, dán Call-Note RM, hỏi đáp AI | `POST /what-if`, `/call-note`, `/chat` (`Layer B+C`) | PII-First Masking → quét injection đa lượt → cách ly số user nhập → `verify_numbers()` + trích dẫn Legal RAG. |
| **Stage 5: Maker–Checker Review** | RM đóng băng snapshot (hoặc kịch bản What-If) trình Checker | `POST /review/submit`, `POST /review/decide` | `Maker != Checker` (`403`); khóa `409` nếu trễ SLA (`SME1338`) hoặc đổi dữ liệu; **Re-Masking** nếu Reject/rút Consent. |
| **Stage 6: Output & Audit** | Khách xem báo cáo sau duyệt & lưu vết kiểm toán | `GET /report`, `GET /audit` | `role=sme` bị chặn `403` nếu `advice_visible=false`; mọi bước nối chuỗi `SHA-256`. |

---

## 2. 5 Điểm Cần Họp Nhanh 15 Phút với BA / PM / PO để Chốt Đồng Bộ

1. **Đồng bộ `D-10` (3 Model ML Local) vào BRD §10.1 & Wireframe:**
   - BRD v2.4 mục §10.1 đang ghi ML là *Out-of-Scope*. Cần thống nhất với BA sửa thành *"Local ML Intelligence Layer (`< 3 MB`, 0 đồng)"* và xác nhận 3 chỗ hiển thị trên Wireframe: (a) đường `ml_seasonal_overlay_vnd`, (b) thẻ `Alt Credit Risk + SHAP` cho HKD, (c) badge `Anomaly / R-19b`.
2. **Đồng bộ Tech Stack (`FastAPI + React`) & Tên Model LLM:**
   - Nhắc BA đổi tham chiếu `Flask e872f77` trong BRD v2.4 sang **FastAPI + React/Vite (`D-11`)**, và đồng bộ tên model `gemini-4-hydrogen` (primary, `store=False`) + `gpt-4o-mini` (fallback) vào BRD §9.5 và file `Business Case.xlsx` của PM.
3. **Chốt kịch bản demo ca khẩn `SME1338` (SLA 2 ngày vs 3 ngày):**
   - Thống nhất trên Business Flow & Kịch bản Video: khi Checker duyệt `SME1338`, hệ thống chủ động bật khóa **`HTTP 409 SLA Breach`** (vì giải ngân mất 3 ngày > hạn chi `2026-12-05` còn 2 ngày), buộc Checker tích xác nhận `override_sla_confirmed = true` (hoặc gợi ý luồng nhanh e-KYC). Đây là điểm ăn điểm rất cao với Giám khảo VPBank.
4. **Quy tắc hiển thị Lãi suất Hòa vốn `9,77%/năm` trên `SME0009`:**
   - Chốt với PO/BA: chỉ hiển thị con số `break_even_rate_pct = 9.77%` ở giao diện nội bộ **`role=rm`** (phục vụ RM thương lượng giữ khách), **tuyệt đối không hiển thị ở màn hình `role=sme`** để giữ kỷ luật định giá RAROC của ngân hàng.
5. **Vệ sinh Bộ Hồ sơ Nộp (`Deliverables`):**
   - Nhờ BA xóa **trang 3 trắng** trong `VINfinity_BRD_v2.4.docx`, gửi file gốc của **#3 `Business Flow.png`** và **#4 `Use Cases.docx`** vào `deliverables/`, và cùng kiểm tra xóa `deliverables/02_BRD/archive/` (`v2.3`) trước ngày `23/12`.
