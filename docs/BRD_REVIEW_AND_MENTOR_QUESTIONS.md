# Đánh giá Tài liệu CashCompass (BRD v2.4 + Theme Kit v1.0) & Bộ Câu hỏi Đánh đổi cho Mentor

**Ngày lập:** `2026-12-14`  
**Đối tượng sử dụng:** Lê Anh Khoa (Main Dev & QA) — rà soát trước khi họp team & trao đổi Mentor  
**Tài liệu đối chiếu:**
- `deliverables/02_BRD/VINfinity_BRD_v2.4.docx` (32 trang, tích hợp B1–B5 từ `BRD_v2.3_RedTeam_Audit_B1_B5.md`)
- `deliverables/00_Theme_Kit/CashCompass_Unified_Document_Theme_v1.0.pdf` (3 trang)
- Codebase hiện tại trên máy (`6d776d5`: FastAPI + React/Vite + `src/agent/llm_gateway.py`)

---

## 1. Tóm tắt Tiến hóa BRD v2.3 → v2.4 & Theme Kit v1.0

1. **Từ v2.3 lên v2.4 (tăng 27 → 32 trang) là bước nhảy vọt về chiều sâu pháp lý & phòng thủ rủi ro tín dụng:**
   - **B1 (Pháp lý 12/2026):** Bổ sung **Luật Các TCTD 32/2024/QH15** (Điều 13 bảo mật, Điều 101 phân tách thẩm định/quyết định, Điều 102 nghĩa vụ mục đích vốn & khả năng trả nợ), **TT 31/2024/TT-NHNN + NĐ 86/2024/ND-CP** (lây lan nhóm nợ chéo CIC & trích lập dự phòng), nghĩa vụ **DPIA/TIA nộp Cục A05 (Bộ Công an)** khi chuyển dữ liệu HKD ra endpoint LLM nước ngoài (Luật 91/2025/QH15 + NĐ 356/2025 + NĐ 330/2026), và tách **Gate C1 (Consent trong app)** khỏi **Gate C2 (`uy_quyen_cic` ký/e-KYC trước Stage 6)**.
   - **B2 (Vận hành Maker-Checker & Rút Consent):** Bổ sung **Monotonic Re-Masking / Revocation** (Reject/Superseded/Consent Withdrawn tự động ẩn lại `advice_visible -> false`), **Pre-Decision Blocking Lock (HTTP 409)** khi `fingerprint_matches = false` hoặc `now + disbursement_days > need_date`, và **Right-to-Withdraw** tức thời.
   - **B3 (What-If Handoff):** Cho phép RM đóng băng kịch bản What-If đã xác nhận với khách hàng (**Scenario-Pinned Snapshot**, ví dụ `SME1091 +2w` → `8,001 tỷ`, chuyển sang `PARTIAL_PLUS_OWNER`) vào vòng Maker-Checker.
   - **B4 (Điểm mù 20 HKD `PERSISTENT_GAP` & Ghép 2 sản phẩm):** Thêm **`R-19b` (`CONDITIONAL_TERM_OUT_CHECK`)** chặn trước 20 HKD `SME1301..1328` có `recovery_week = None` (17 case hết horizon + 3 case nông nghiệp thu vụ mùa `08/04/2027`) và nợ cũ lớn (VD `SME1301` nợ/doanh thu `3,3×`), đồng thời bổ sung quy tắc **Multi-Facility Residual Stacking** + hợp nhất checklist Screen 6. Tách bạch rõ `[Market]` (HKD hiếm có BCTC) vs `[Data]` (40/50 HKD có `bctc = 'co_san'`).
   - **B5 (AI Guardrails & Pre-Approval Firewall):** Chuẩn hóa thứ tự **PII-First Masking → Multi-Turn History Injection Scan**, **User Hypothetical Quarantine** (số user tự nhập chỉ đi vào tham số What-If, không lọt vào tập số xác thực của `verify_numbers()`), **Hard Pre-Approval Firewall** (ẩn `trace.benefit`, lược bỏ tín hiệu vay với SME chưa duyệt, chặn tư vấn sản phẩm bằng lời cả Live & Offline), và **Server-Side Narrative Re-Verification**.
2. **Theme Kit v1.0:** Chuẩn hóa đồng bộ bộ 10 deliverables theo phong cách *Deep Forest (`#063729`) + VPBank Emerald (`#009B4D`) + Crimson (`#C8102E`) + Champagne Gold (`#C99A2E`)* theo tỷ lệ `70 / 20 / 8 / 2`, font song hành (`Plus Jakarta Sans` cho HTML/PDF/Diagrams, `Segoe UI` cho Office), blueprint đúng **10 slides** cho Deliverable #1 và quy tắc đặt tên chuẩn cho từng file nộp.

---

## 2. Đánh giá & Đề xuất Riêng cho Main Dev (Trước khi bàn với Team)

### Đề xuất 1 — KHẨN: Đối soát ngay sai lệch Baseline Codebase (`e872f77` vs `H4B_Vinfinity`)
- **Phát hiện:** BRD v2.4 ghi codebase baseline là **`commit e872f77`** với stack **Python/Flask** (`app/api.py`, `app/store.py`, `cashcompass/web/app.js`, `34/34 pytest`) và `gemini-3.5-flash` (`$1.50/$9.00`), trong khi workspace hiện tại trên máy Khoa đang là **`commit 6d776d5`** với **FastAPI + React/Vite** và `src/agent/llm_gateway.py` dùng `gemini-4-hydrogen` + OpenAI `gpt-4o-mini` fallback (`6/6 pytest`).
- **Hành động đề xuất:** Hỏi ngay team xem nhánh/repo `e872f77` (Flask) có tồn tại thực tế hay đó là bản khung/spec nháp của BA/PM. **Tuyệt đối không duy trì 2 kiến trúc song song** khi chỉ còn 9 ngày tới `23/12`:
  - *Phương án A (Khuyên dùng nếu chưa có code Flask hoàn chỉnh):* Giữ **FastAPI + React/Vite** (OpenAPI tự sinh cho Deliverable #7, Frontend team chỉ sửa trong `frontend/` đúng rule GitHub đã thiết lập) rồi cập nhật lại tên module/commit hash trong BRD v2.4 trước khi nộp.
  - *Phương án B (Nếu team đã có sẵn MVP chạy được ở commit `e872f77` thật):* Kéo repo đó về hợp nhất ngay với `llm_gateway.py` (Gemini + OpenAI fallback) của Khoa để tránh lệch đường ray.

### Đề xuất 2 — Kéo các kiểm soát B2–B5 từ `[v2.4 Spec — Round 3]` vào MVP Vòng 2
- Trong BRD v2.4 trang 1 ghi nhãn các cơ chế B2–B5 là `[v2.4 Spec — Round 3 / Pre-Pilot]`, chưa có trong `e872f77`. Thực tế với vai trò Main Dev, các kiểm soát này rất rẻ để code ngay trong MVP Vòng 2 (`R-19b` ~15 dòng Python; `Monotonic Re-Masking` + `HTTP 409 SLA/Fingerprint Lock` ~40 dòng API/DB; `Scenario-Pinned Snapshot` ~30 dòng; `User Hypothetical Quarantine` ~20 dòng).
- **Lợi thế:** Khi làm thật ngay ở Vòng 2, sản phẩm khớp **100%** với bản BRD v2.4 xuất sắc của đội, ăn trọn điểm `MVP/Feature Quality (25%)` & `Technical Docs (20%)`, lại đỡ phải sửa gấp trong 32h Hackathon Vòng 3.

### Đề xuất 3 — Tập trung 100% vào Deterministic + Guardrails, cắt bỏ ML nặng không cần thiết
- BRD §10.1 đã chốt **Out-of-Scope** cho `ML-based sales/revenue re-forecasting` ở MVP Vòng 2. Điều này rất khôn ngoan vì đề bài nhấn mạnh *"model size and number of agents do not by themselves earn marks"*.
- Đề xuất với team: Tầng tính toán dùng 100% Python tất định (`50/50`, `684/684`, `R-01..R-25`), phần "AI thực chất" dồn vào **8 read-only tools + What-If tương tác + Verify số (`verify_numbers()`) + Gemini→OpenAI Fallback + SHA-256 Audit Chain** — vừa nhẹ, vừa dễ viết test, vừa khớp tuyệt đối với Deliverable #8 (`Prompt Engineering Document`).

### Đề xuất 4 — Vệ sinh Tài liệu (Document Hygiene) trước khi chốt Vòng 2
- Xóa **trang 3 trắng** trong `VINfinity_BRD_v2.4.docx` (trong `Theme Kit` trang 3 có nhắc lỗi blank page tương tự).
- Đồng bộ tên model/giá LLM trong BRD §9.5 (`gemini-3.5-flash`) và Deliverable #8 với `src/agent/llm_gateway.py` (`gemini-4-hydrogen` + `gpt-4o-mini` fallback).
- Khi đóng gói `.zip` cuối cùng (`23/12`), **bắt buộc xóa/loại thư mục `deliverables/02_BRD/archive/` (`v2.3`)** để không vi phạm lỗi dư file bản cũ mà Theme Kit đã cảnh báo.

---

## 3. 6 Câu hỏi Khó mang tính Đánh đổi để Bàn với Mentor (VPBank / Thực chiến)

Đây là các câu hỏi chạm đúng điểm giao giữa **Rủi ro Tín dụng — Pháp lý NHNN/PDPL — Tốc độ Vận hành — Thiết kế AI** (rất hợp hỏi tại Q&A VPBank hoặc với Mentor ngành Ngân hàng):

1. **Tín dụng vs Tỷ lệ duyệt (`R-19b` — 20 HKD thâm hụt dai dẳng):**
   > *"Trong danh mục giả lập có 20 Hộ kinh doanh (`SME1301..1328`) biên gộp vẫn dương nhưng dòng tiền 26 tuần không bao giờ hồi về trên mức đệm (`recovery_week = None`) và dư nợ cũ cao (có hộ gấp `3,3×` doanh thu năm). Trong thực tế thẩm định tại VPBank, khi gặp hồ sơ ngắn hạn như vậy nên **từ chối/chặn cứng** để tránh đảo nợ ngầm, hay **cho vay có điều kiện** kèm xác minh lịch trả gốc & chuyển sang hạn mức trung hạn/cơ cấu nợ?"*

2. **Pháp lý Thông tư 29/2026 vs Luật TCTD 32/2024 cho HKD (`SME1338` — 368 triệu):**
   > *"Thông tư 29/2026 nâng ngưỡng miễn phương án sử dụng vốn khả thi lên `≤ 400 triệu` đối với nhu cầu phục vụ đời sống/thẻ tín dụng (Điều 102(2)), nhưng HKD vay vốn lưu động kinh doanh (như `SME1338` cần `368 triệu`) vẫn chịu Điều 102(1). Với món nhỏ dưới 400 triệu qua kênh số (Hilo/Hi1), ngân hàng thực tế áp dụng **mẫu phương án sử dụng vốn & nguồn trả nợ rút gọn tự điền từ hóa đơn điện tử** thì có đủ đáp ứng kiểm toán NHNN không?"*

3. **Tốc độ Giải ngân Khẩn (`2 ngày`) vs Kiểm soát 4 Mắt + Ủy quyền CIC (`Gate C2`):**
   > *"Với ca khẩn `SME1338` chỉ còn `2 ngày` tới hạn thanh toán, nếu áp đủ Maker–Checker 2 người + khóa SLA (HTTP 409 nếu trễ hạn) + bắt buộc có `uy_quyen_cic` ký/e-KYC (`Gate C2`) trước Stage 6 thì rất dễ lỡ hạn chi của khách. Thực tế VPBank cân bằng thế nào giữa **luồng nhanh (e-KYC + OTP ngay trên NEOBiz/Hilo)** và **kiểm soát 4 mắt**?"*

4. **Business Case (`Soft FTE` vs `Hard P&L`) & Hạ tầng LLM (`PDPL 91/2025`):**
   > *"Business Case của nhóm hiện mới tính lợi ích bảo thủ từ thời gian RM tiết kiệm (`9h → 4h`), chưa cộng NII tăng thêm và Expected Loss tránh được nhờ chặn lỗ cấu trúc (`SME0007`). Theo góc nhìn Ban lãnh đạo Ngân hàng, nên giữ **Floor Case (chỉ FTE)** để an toàn hay thêm **P&L tín dụng**? Ngoài ra, để tuân thủ Luật Bảo vệ DLCN 91/2025 & Cục A05, ngân hàng thực tế ưu tiên **LLM đặt trên VPC tại Việt Nam/on-premise** (tốn thêm OpEx hạ tầng) hay **Enterprise Zero-Retention API kèm hồ sơ DPIA/TIA nộp A05**?"*

5. **Đạo đức Tư vấn vs Kỷ luật Định giá (`RAROC` trên ca Thị trường `SME0009`):**
   > *"Ở trường hợp thị trường (`SME0009`), sản phẩm VPBank đứng thứ 2 và hệ thống đang tính ra **mức lãi suất hòa vốn (`break-even <= 9,77%/năm`)** để thắng đối thủ. Nếu hiển thị trực tiếp con số hòa vốn này cho RM trong giao diện tư vấn thì có vi phạm kỷ luật định giá theo rủi ro (`RAROC`) hay dễ khiến RM xin ngoại lệ giảm giá quá mức không?"*

6. **Độ khắt khe của AI Verifier vs Trải nghiệm Hỏi-Đáp Tự nhiên:**
   > *"Nhóm dùng lớp kiểm chứng số nghiêm ngặt (`verify_numbers()` + cách ly số người dùng tự nhập trong What-If): mọi con số AI viết ra không khớp từng bit với Engine sẽ bị ép retry/fallback. Với người dùng Việt Nam hay hỏi làm tròn hoặc ước lượng (VD 'khoảng 4 tỷ' thay vì '4,035 tỷ'), ngưỡng dung sai làm tròn nên thiết kế thế nào để vừa **0% ảo giác số liệu**, vừa không làm AI bị rơi về fallback quá nhiều?"*
