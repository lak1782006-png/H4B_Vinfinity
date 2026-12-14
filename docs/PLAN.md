> **Quy tắc làm việc (Command-Gated Updates):** Mọi bước trao đổi, giải đáp, brainstorming và thử nghiệm diễn ra trên khung chat trước. Các file trong thư mục `docs/` **chỉ được cập nhật nội dung mới khi người dùng xác nhận hợp lý và ra lệnh ghi nhận/cập nhật**.

# KẾ HOẠCH DỰ ÁN — CASHCOMPASS (HACK4BIZ 2026 ROUND 2 — TEAM VINFINITY)

**Ngày khởi tạo:** `2026-12-09` · **Cập nhật gần nhất:** `2026-12-14`  
**Thư mục gốc:** `d:\05_Work_Temporary\Projects\H4B_Vinfinity`  
**Tên sản phẩm:** **CashCompass** — *"Know the gap early. Fund it right, or don't borrow."*  
**Đề tài:** Topic 1 — **AI Working Capital Financing Agent** (Đối tác chiến lược: **VPBank**)  
**Đội hình & Vai trò:** Nguyễn Xuân Quang (PM) · Nguyễn Minh Quang (PO) · Nguyễn Ngọc Quân (BA) · **Lê Anh Khoa (Main Dev & QA)**

---

## 1. Mục tiêu & Ràng buộc Cốt lõi

| Hạng mục | Nội dung đã chốt |
| :--- | :--- |
| **Mục tiêu chính** | Lọt vào **Top 4** toàn cuộc thi (Top 2 của Topic 1, công bố `31/12/2026`) để tiến vào Chung kết Hackathon 32h tại BUV (`08/01–10/01/2027`). Hoàn thành đầy đủ bộ deliverables Vòng 2 với điểm cao trên cả 4 tiêu chí chấm (BA 30%, Solution Design 25%, MVP 25%, Docs & Presentation 20%). |
| **Phạm vi cốt lõi (In-Scope)** | Xây dựng **CashCompass MVP** end-to-end theo kiến trúc **Lai 3 Tuyến Phòng Thủ (`D-10`)**: 3 Model ML tự train local (`.joblib`) + Lõi Quy tắc Python (`R-01..R-25`, `BR-01..BR-23`, Monte Carlo CFaR, SciPy MILP `R-18`) + 2 Vai trò LLM Agent (Financial Advisory + Legal/Compliance Critic dùng Versioned Legal RAG) + Maker-Checker & Audit SHA-256 + Theme Kit v1.0, chạy chuẩn 4 ca demo (`SME0009`, `SME1091`, `SME0007`, **`SME1338`**). |
| **Ngoài phạm vi (Out-of-Scope)** | Không dùng ML để thay thế công thức kế toán $B(k)$ hay 10 luật cứng Phụ lục A; không fine-tune LLM học thuộc pháp luật; không chia >3 LLM agent gây chậm/tốn token; không phê duyệt tín dụng, giải ngân hay ký hợp đồng tự động (Luật TCTD 32/2024 Điều 102(4)); giữ Supervised PD trên dữ liệu vỡ nợ thật 24–36 tháng cho Phase 2–3 Production Roadmap. |
| **Ràng buộc (Thời gian / Pháp lý / Nộp bài)** | • **Deadline Vòng 2:** `23:59 ngày 23/12/2026` (còn **9 ngày** kể từ `14/12`; nộp 1 lần duy nhất dạng `.zip` qua Google Form).<br>• **Webinar #2 với VPBank:** `18:30 – 20:00 ngày 14/12/2026`.<br>• **Pháp lý & Bảo vệ người dùng (Mục 6.4 & B1–B5):** Consent tách rời 2 tầng CIC (`Gate C1` + `Gate C2`), Monotonic Re-Masking / Revocation, Pre-Decision Blocking Lock (HTTP 409), PII-First Masking, SHA-256 hash-chained audit trail.<br>• **GitHub Private:** Chỉ Main Dev sửa `src/`, `backend/`, `scripts/`, `docs/`, `tests/`; thành viên khác chỉ sửa `frontend/` qua PR (`Frontend Scope Guard`). |

---

## 2. Kiến trúc Hệ thống — Mô hình Lai "3 Tuyến Phòng Thủ" (`D-10`)

**Nguyên tắc tương tác & ranh giới quyền hạn (`1 ↔ 2 ↔ 3`):**
- **`2 → 1`:** Lõi Python (Tầng 2) cung cấp feature kế toán sạch (`CCC`, `DSO`, `DQ06`, `cash_runway`) cho Tầng 1 ML (*cấm* dùng nhãn `if/else` của Tầng 2 làm nhãn giả train Tầng 1).
- **`1 → 2`:** Tầng 1 ML gửi **Seasonal Overlay**, **Alternative Risk Score**, **Anomaly Flag** sang Tầng 2 để cảnh báo sớm (`BR-20`), kiểm tra tăng cường (`R-19b`) và so sánh rủi ro mùa vụ (*cấm* ghi đè `Reference B(k)` `50/50` và Phụ lục A `684/684`).
- **`3 ↔ 1 & 2`:** Tầng 3 LLM gọi Tầng 1 & Tầng 2 thuần qua **Read-Only Tools**; mọi câu trả lời của Tầng 3 bắt buộc quay ngược `3 → 2 (Verifier Gate)` trước khi tới UI & Con người (`RM Maker → Credit Checker`).

**3 Khối Chuyên trách (Hybrid Specialist Multi-Agent — 0 đồng train local, `< 3 MB` checkpoints):**

1. **Tuyến 1 — Data & Real-Time Signal Worker (`src/ml/`, Event-driven, 0 token LLM, `< 50ms`):**
   - **ML Model #1 — Seasonal Cashflow Forecaster:** Train trên 16.200 dòng `monthly_financials` + 207k sao kê để học quy luật mùa vụ thật (T12 đỉnh `4,13 tỷ` → T1–T2 tụt `−14,8%` xuống `3,52 tỷ`), tạo lớp **ML Seasonal Overlay** phát hiện lỗ hổng ẩn Tuần 5–13 mà bảng tĩnh phẳng (`913M/tuần`) bỏ sót.
   - **ML Model #2 — Alternative Credit Risk Scorer (`LightGBM` + SHAP/Feature Attribution):** Train **không dùng cột CIC hay BCTC** (khai thác tách biệt `cash_runway` `1,48` tháng ở CIC 1 vs `0,96` tháng ở CIC 2–5) để chấm điểm rủi ro thay thế cho **Hộ kinh doanh** & xếp hạng ưu tiên danh mục (`BR-20`) trước `Gate C2`.
   - **ML Model #3 — Behavioral Anomaly Detector (`Isolation Forest`):** Bắt bất thường hành vi (`rut_von_chu`, 20 HKD `SME1301..1328` gánh nợ cũ cao, lỗ cấu trúc `SME0007`) không cần nhãn vỡ nợ giả.
   - **Real-Time Event Listener:** Chỉ đánh thức LLM khi sao kê/hóa đơn/tỷ giá mới làm vượt ngưỡng rủi ro.

2. **Tuyến 2 — Financial & Economic Core + Advisory Agent (`src/core/` + `src/agent/` LLM #1):**
   - **Deterministic Engine (`R-01..R-25`):** `Reference B(k)` (`50/50`), 10 luật Phụ lục A (`684/684`), CCC/WC turnover, VPBank Alt (Mục 6.3), `R-19`/`R-19b`, checklist Thông tư 39 & dự thảo Phương án sử dụng vốn (Điều 102(1) Luật TCTD 32/2024).
   - **Định lượng Bổ trợ:** **Monte Carlo CFaR (P50/P90/P95)** đo xác suất trễ nguồn trả nợ + **SciPy MILP Blended Optimizer (`R-18`)** tối ưu ghép 2 kênh rẻ hơn baseline BTC.
   - **Financial Advisory Agent (LLM #1 — `LLMGateway` Gemini `gemini-4-hydrogen` `store=False` → OpenAI `gpt-4o-mini` → Deterministic):** Điều phối Multi-Tool What-If/Counterfactual (`SME1091`, `SME0007`), **RM Call-Note → Scenario-Pinned Snapshot (`BR-15/16`)**, và chuyển giọng Dual-Persona (Chủ HKD vs Credit Reviewer).

3. **Tuyến 3 — Legal & Compliance Critic + Governance (`backend/` + `knowledge/legal_corpus.json`):**
   - **Cổng Luật Cứng (Python) + Versioned Legal RAG (KHÔNG fine-tune LLM học luật):** Tra cứu & trích dẫn chính xác Điều/Khoản/Ngày hiệu lực từ `knowledge/legal_corpus.json` (Luật TCTD 32/2024, TT 39/2016 + TT 29/2026, TT 31/2024, Luật 91/2025 PDPL + Cục A05, NĐ 70/2025).
   - **Legal & Compliance Critic (LLM #2 nhẹ) + B5 Guardrails:** PII-First Masking → Multi-Turn Injection Scan → User Hypothetical Quarantine → `verify_numbers()` + Semantic Social-Engineering Check → Hard Pre-Approval Firewall → Server-Side Narrative Re-Verification.
   - **Audit & Maker-Checker (`backend/`, đang chốt `O-07` FastAPI vs Flask `e872f77`):** Consent C1/C2 + Right-to-Withdraw, `SHA-256 input_fingerprint`, `SHA-256 hash-chained audit trail`, Maker $\neq$ Checker (`HTTP 403`), Pre-Decision Blocking Lock (`HTTP 409`), Monotonic Re-Masking.

4. **Tầng Giao diện Web UI (`frontend/`, chuẩn Theme Kit v1.0):**
   - Bảng màu *Deep Forest (`#063729`) + VPBank Emerald (`#009B4D`) + Crimson (`#C8102E`) + Champagne Gold (`#C99A2E`)*, song ngữ VI/EN, Dark/Light mode, hiển thị biểu đồ dòng tiền kèm ML Seasonal Overlay / CFaR, điểm ML & lý do SHAP, RM Call-Note & Maker-Checker Gate.

---

## 3. Lộ trình Thực hiện Cá nhân (Cập nhật `14/12 – 23/12/2026`)

| Giai đoạn | Thời gian | Đầu việc & Đầu ra bắt buộc | Tiêu chuẩn hoàn thành (DoD) |
| :--- | :---: | :--- | :--- |
| **Phase 0: Khởi tạo & Guardrails** | `09/12 – 14/12` *(Xong)* | Workspace, `docs/`, GitHub Private `Frontend Scope Guard`, `llm_gateway.py` (Gemini+OpenAI), đối soát `practice_set`, tiếp nhận BRD v2.4 & Theme Kit v1.0. | `verify_practice_set.py` **50/50 & 684/684**; `pytest` **6/6 passed**; lưu trữ đủ tài liệu BRD/Theme Kit vào `deliverables/`. |
| **Phase 1: Đồng bộ Baseline, Core & ML Local** | `15/12 – 16/12` | Chốt `O-07` & `O-10` với team; hoàn thiện `src/core/` (`R-01..R-25`, `R-19b`, `R-18` SciPy MILP, Monte Carlo CFaR) và `src/ml/` (3 model `.joblib`: Seasonal Forecaster, LightGBM Risk + SHAP, Isolation Forest) + unit tests. | `pytest` pass 100% trên practice set, 4 ca demo (`SME0009`, `SME1091`, `SME0007`, `SME1338`), 3 checkpoint ML `< 3 MB` có báo cáo benchmark CV/MAE/Anomaly. |
| **Phase 2: Backend API, 2 LLM Agents & Legal RAG** | `17/12 – 18/12` | Xây `knowledge/legal_corpus.json` (Versioned Legal RAG), tích hợp Advisory Agent (8 tools + What-If + RM Call-Note Parser) + Legal/Compliance Critic + `SHA-256` hash-chain + Maker-Checker (`403`/`409`/Re-Masking) vào `backend/` & export OpenAPI. | Backend chạy E2E qua Swagger/pytest; 2 System Prompt khớp 100% Deliverable #8 (`Prompt Engineering Doc`); độ trễ `< 3s`/lượt. |
| **Phase 3: Frontend UI & Tích hợp Team** | `19/12 – 20/12` | Hướng dẫn team triển khai `frontend/` (theo `CONTRIBUTING.md` + Theme Kit v1.0), review & merge PR vào `main`, nối API thật trên 4 tình huống demo. | Luồng 4 bước + Consent + What-If + Maker-Checker + Báo cáo in chạy trơn tru trên trình duyệt. |
| **Phase 4: E2E Testing, Docs & Video Demo** | `21/12 – 22/12` | Chạy `pytest` + batch 1.350 hồ sơ, đồng bộ commit hash giữa code, README (`Testing` 4 tình huống), API Spec, Sequence Diagram, Prompt Doc; quay **Video Demo 3–5 phút** từ đúng commit đóng băng. | 0 số chưa kiểm chứng, 0 PII lộ trong log/video, xóa trang trắng & bản `archive/v2.3` trước khi đóng gói. |
| **Phase 5: Đóng gói & Nộp bài** | `23/12/2026` *(trước 20:00)* | Kiểm tra chéo đủ 10/11 deliverables theo `Theme Kit Map`, dry-run clean checkout, nén `.zip` và nộp **1 lần duy nhất** trước `23:59`. | Form BTC xác nhận nộp thành công; repo sẵn sàng cho Vòng 3 (32h Hackathon). |

---

## 4. Tiêu chí Đánh giá / Chuyển hướng & Vận hành Công cụ

- **Đạt (Go):** Chốt `O-07` (stack duy nhất) trong sáng `15/12`; hoàn thành Backend + Engine trước `18/12`; ghép xong Frontend trước `20/12`.
- **Điều chỉnh (Adjust):**
  - Nếu Kiro AWS License (`O-05`) vẫn chưa kích hoạt sau khi hỏi Buddy, tiếp tục toàn bộ dev qua Antigravity + Gemini/OpenAI Gateway, không để block tiến độ.
  - Nếu trong lúc code thiếu thời gian cho tính năng phụ, ưu tiên tuyệt đối 17 `Must` requirements trong BRD (`BR-01..03, 05..10, 12..14, 16..19`) trước các `Should/Could`.
- **Dừng / Đổi hướng (Kill / Pivot):** Không phát triển thêm ML re-forecast doanh thu hoặc model nặng ngoài phạm vi BRD §10.1.
