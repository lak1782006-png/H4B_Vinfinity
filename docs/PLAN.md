> **Quy tắc làm việc (Command-Gated Updates):** Mọi bước trao đổi, giải đáp, brainstorming và thử nghiệm diễn ra trên khung chat trước. Các file trong thư mục `docs/` **chỉ được cập nhật nội dung mới khi người dùng xác nhận hợp lý và ra lệnh ghi nhận/cập nhật**.

# KẾ HOẠCH DỰ ÁN — CASHCOMPASS (HACK4BIZ 2026 ROUND 2 — TEAM VINFINITY)

**Ngày khởi tạo:** `2026-12-09` · **Cập nhật gần nhất:** `2026-12-20`  
**Thư mục gốc:** `d:\05_Work_Temporary\Projects\H4B_Vinfinity`  
**Tên sản phẩm:** **CashCompass** — *"Know the gap early. Fund it right, or don't borrow."*  
**Đề tài:** Topic 1 — **AI Working Capital Financing Agent** (Đối tác chiến lược: **VPBank**)  
**Đội hình & Vai trò:** Nguyễn Xuân Quang (PM) · Nguyễn Minh Quang (PO) · Nguyễn Ngọc Quân (BA) · **Lê Anh Khoa (Main Dev & QA)**

---

## 1. Mục tiêu & Ràng buộc Cốt lõi

| Hạng mục | Nội dung đã chốt |
| :--- | :--- |
| **Mục tiêu chính** | Lọt vào **Top 4** toàn cuộc thi (Top 2 của Topic 1, công bố `31/12/2026`) để tiến vào Chung kết Hackathon 32h tại BUV (`08/01–10/01/2027`). Hoàn thành đầy đủ bộ deliverables Vòng 2 với điểm cao trên cả 4 tiêu chí chấm (BA 30%, Solution Design 25%, MVP 25%, Docs & Presentation 20%). |
| **Phạm vi cốt lõi (In-Scope)** | Xây dựng **CashCompass MVP** end-to-end theo khung **5+2 (`M01–M05`, `L01–L02`)** & kiến trúc **`D-13` (`Unified Cold-Start → Adaptive ML Lifecycle`, nâng cấp từ `D-10` để khớp 100% BRD v2.9 §9.3C)**: Tầng Cold-Start/Exploratory (`Historical Seasonal Profile` + What-If preset, `Cashflow Health Score` 0–100 minh bạch cho HKD, `Isolation Forest` / `median-MAD` thuần quá khứ + giao diện/cổng mở khóa `Adaptive ML` Phase 2) + Lõi Quy tắc Python (`R-01..R-25` khớp 54 ACs của D04 & BF v3.2, 7 outcomes, `R-19b` pre-submit gate, Monte Carlo CFaR, SciPy MILP `R-18`) + 2 Vai trò LLM Agent (Financial Advisory + Legal/Compliance Critic dùng Versioned Legal RAG) + Maker-Checker & Audit SHA-256 + Theme Kit v1.0, chạy chuẩn 4 ca demo (`SME0009`, `SME1091`, `SME0007`, **`SME1338`**). |
| **Ngoài phạm vi (Out-of-Scope)** | Không dùng ML để thay thế công thức kế toán $B(k)$ hay 10 luật cứng Phụ lục A; không fine-tune LLM học thuộc pháp luật; không chia >3 LLM agent gây chậm/tốn token; không phê duyệt tín dụng, giải ngân hay ký hợp đồng tự động (Luật TCTD 32/2024 Điều 102(4)); giữ Supervised PD trên dữ liệu vỡ nợ thật 24–36 tháng cho Phase 2–3 Production Roadmap. |
| **Ràng buộc (Thời gian / Pháp lý / Nộp bài)** | • **Deadline Vòng 2:** `23:59 ngày 23/12/2026` (còn **9 ngày** kể từ `14/12`; nộp 1 lần duy nhất dạng `.zip` qua Google Form).<br>• **Webinar #2 với VPBank:** `18:30 – 20:00 ngày 14/12/2026`.<br>• **Pháp lý & Bảo vệ người dùng (Mục 6.4 & B1–B5):** Consent tách rời 2 tầng CIC (`Gate C1` + `Gate C2`), Monotonic Re-Masking / Revocation, Pre-Decision Blocking Lock (HTTP 409), PII-First Masking, SHA-256 hash-chained audit trail.<br>• **GitHub Private:** Chỉ Main Dev sửa `src/`, `backend/`, `scripts/`, `docs/`, `tests/`; thành viên khác chỉ sửa `frontend/` qua PR (`Frontend Scope Guard`). |

---

## 2. Kiến trúc Hệ thống — Mô hình Lai "3 Tuyến Phòng Thủ" (`D-10`)

**Nguyên tắc tương tác & ranh giới quyền hạn (`1 ↔ 2 ↔ 3`):**
- **`2 → 1`:** Lõi Python (Tầng 2) cung cấp feature kế toán sạch (`CCC`, `DSO`, `DQ06`, `cash_runway`) cho Tầng 1 ML (*cấm* dùng nhãn `if/else` của Tầng 2 làm nhãn giả train Tầng 1).
- **`1 → 2`:** Tầng 1 ML gửi **Seasonal Overlay**, **Alternative Risk Score**, **Anomaly Flag** sang Tầng 2 để cảnh báo sớm (`BR-20`), kiểm tra tăng cường (`R-19b`) và so sánh rủi ro mùa vụ (*cấm* ghi đè `Reference B(k)` `50/50` và Phụ lục A `684/684`).
- **`3 ↔ 1 & 2`:** Tầng 3 LLM gọi Tầng 1 & Tầng 2 thuần qua **Read-Only Tools**; mọi câu trả lời của Tầng 3 bắt buộc quay ngược `3 → 2 (Verifier Gate)` trước khi tới UI & Con người (`RM Maker → Credit Checker`).

**3 Khối Chuyên trách (Hybrid Specialist Multi-Agent — 0 đồng train local, `< 3 MB` checkpoints):**

1. **Tuyến 1 — Data & Real-Time Signal Worker (`src/ml/` theo `D-13`, tuân thủ BRD v2.9 §9.3C, 0 token LLM, `< 50ms`):**
   - **Khối 3.1 — Seasonal Lifecycle (`Data Sufficiency Gate`):** `< 24` tháng → **Chế độ 1 Cold-Start** (`Historical Seasonal Profile` từ 12 tháng `monthly_financials` + nút Preset What-If `revenue_shock_pct`, không ghi đè `B(k)`, công bố cỡ mẫu `n=50` HKD & không tuyên bố accuracy); `≥ 24–36` tháng → **Chế độ 2 Adaptive** (*Thiết kế + Interface* `Rolling-Origin ML Forecaster` theo Champion–Challenger).
   - **Khối 3.2 — Alternative Cashflow Health Lifecycle (`Outcome Sufficiency Gate`):** `0` nhãn vỡ nợ thật → **Chế độ 1 Cold-Start** (`Cashflow Health Score` 0–100 từ 4 chỉ số SoR `cash_runway`, `DQ06`, HĐĐT, ổn định sao kê quá khứ — không dùng CIC/BCTC, không quy ra PD, kèm kiểm tra độ nhạy trọng số `±20%`); `≥ 18–36` tháng nhãn `90+ DPD` độc lập + calibration + reject inference + PSI drift + rollback → **Chế độ 2 Adaptive** (*Thiết kế + Interface* `LightGBM + SHAP`).
   - **Khối 3.3 — Behavioral Anomaly Screener (`Isolation Forest` / `median-MAD`):** Unsupervised thuần dữ liệu **quá khứ** trên 207k `bank_transactions` (bắt `rut_von_chu`, không dùng 26 tuần tương lai hay nhãn engine, `contamination` cố định `3%–5%`, mỗi cờ giải thích từ dữ liệu chính SME đó theo Red Line #4 + disclaimer Red Line #3, không báo hit-rate).
   - **Bất biến P0:** Tắt/bật Tuyến 1 giữ nguyên 100% `B(k)` `50/50`, Phụ lục A `684/684`, `R-19` và `R-19b`.

2. **Tuyến 2 — Financial & Economic Core + Advisory Agent (`src/core/` + `src/agent/` LLM #1):**
   - **Deterministic Engine (`R-01..R-25`):** `Reference B(k)` (`50/50`), 10 luật Phụ lục A (`684/684`), CCC/WC turnover, VPBank Alt (Mục 6.3), `R-19`/`R-19b`, checklist Thông tư 39 & dự thảo Phương án sử dụng vốn (Điều 102(1) Luật TCTD 32/2024).
   - **Định lượng Bổ trợ:** **Monte Carlo CFaR (P50/P90/P95)** đo xác suất trễ nguồn trả nợ + **SciPy MILP Blended Optimizer (`R-18`)** tối ưu ghép 2 kênh rẻ hơn baseline BTC.
   - **Financial Advisory Agent (LLM #1 — `LLMGateway` Gemini `gemini-4-hydrogen` `store=False` → OpenAI `gpt-4o-mini` → Deterministic):** Điều phối Multi-Tool What-If/Counterfactual (`SME1091`, `SME0007`), **RM Call-Note → Scenario-Pinned Snapshot (`BR-15/16`)**, và chuyển giọng Dual-Persona (Chủ HKD vs Credit Reviewer).

3. **Tuyến 3 — Legal & Compliance Critic + Governance (`backend/` + `knowledge/legal_corpus.json`):**
   - **Cổng Luật Cứng (Python) + Versioned Legal RAG (KHÔNG fine-tune LLM học luật):** Tra cứu & trích dẫn chính xác Điều/Khoản/Ngày hiệu lực từ `knowledge/legal_corpus.json` (`2026.12.20-v2-audited`: Luật TCTD 32/2024 Điều 13/102(1)-(2)/102(4), TT 39/2016 + TT 29/2026 Điều 2, TT 31/2024 Điều 8/10, Luật 91/2025 PDPL Điều 9/10/20/21 + Cục A05, NĐ 254/2026 thay NĐ 70/2025 từ `01/07/2026`).
   - **Legal & Compliance Critic (LLM #2 nhẹ) + B5 Guardrails:** PII-First Masking → Multi-Turn Injection Scan → User Hypothetical Quarantine → `verify_numbers()` + Semantic Social-Engineering Check → Hard Pre-Approval Firewall → Server-Side Narrative Re-Verification.
   - **Audit & Maker-Checker (`backend/`, đang chốt `O-07` FastAPI vs Flask `e872f77`):** Consent C1/C2 + Right-to-Withdraw, `SHA-256 input_fingerprint`, `SHA-256 hash-chained audit trail`, Maker $\neq$ Checker (`HTTP 403`), Pre-Decision Blocking Lock (`HTTP 409`), Monotonic Re-Masking.

4. **Tầng Giao diện Web UI (`frontend/`, chuẩn Theme Kit v1.0):**
   - Bảng màu *Deep Forest (`#063729`) + VPBank Emerald (`#009B4D`) + Crimson (`#C8102E`) + Champagne Gold (`#C99A2E`)*, song ngữ VI/EN, Dark/Light mode, hiển thị biểu đồ dòng tiền kèm ML Seasonal Overlay / CFaR, điểm ML & lý do SHAP, RM Call-Note & Maker-Checker Gate.

---

## 3. Lộ trình Thực hiện Cá nhân (Cập nhật `16/12 – 23/12/2026` theo `D-11`)

> **Phân công đã chốt (`D-11`):** Main Dev tập trung 100% vào **Backend (`backend/`) + Lõi (`src/core/`) + 3 Local ML (`src/ml/`) + AI Flow & Legal RAG (`src/agent/`, `knowledge/`) + QA/Docs (#6, #7, #8, #10)**; team Frontend triển khai `frontend/` song song qua GitHub PR (`Frontend Scope Guard`) dựa trên Swagger `/docs`.

| Giai đoạn | Thời gian | Đầu việc & Đầu ra bắt buộc | Tiêu chuẩn hoàn thành (DoD) |
| :--- | :---: | :--- | :--- |
| **Phase 0: Khởi tạo & Guardrails** | `09/12 – 14/12` *(Xong)* | Workspace, `docs/`, GitHub Private `Frontend Scope Guard`, `llm_gateway.py` (Gemini+OpenAI), đối soát `practice_set`, tiếp nhận BRD v2.4 & Theme Kit v1.0. | `verify_practice_set.py` **50/50 & 684/684**; `pytest` **6/6 passed**; lưu trữ đủ tài liệu BRD/Theme Kit vào `deliverables/`. |
| **Ngày 1: Khung API Contract & GitHub Push** | `16/12` *(Hôm nay)* | Dựng khung **FastAPI API Contract (`backend/`)** khai báo đủ 3 lớp (`A + B + C`), mock chuẩn 4 ca demo chạy được cả khi không có file SQLite; đẩy repo lên **GitHub Private** & bật branch ruleset + `Frontend Scope Guard` cho team Frontend. | Swagger `/docs` chạy mượt đủ 11 endpoints `/api/v1/*`; `pytest` contract tests pass 100%; team Frontend clone & xem được `/docs`. |
| **Ngày 2: Lõi Tài chính `src/core/` (A) + Kiểm soát (C)** | `17/12` | Hoàn thiện `src/core/` (`R-01..R-25`, `R-19b`, `R-18` SciPy MILP, Monte Carlo CFaR, VPBank Alt, checklist TT 39 & dự thảo PA sử dụng vốn) + nối vào `backend/` cùng **Layer C** (Consent C1/C2, Right-to-Withdraw, Monotonic Re-Masking, HTTP 409 Lock, Maker-Checker HTTP 403, Audit SHA-256). | `pytest` pass **50/50 & 684/684** + 4 ca demo (`SME0009`, `SME1091`, `SME0007`, `SME1338`) + unit test kiểm soát B2–B5. |
| **Ngày 3: AI Flow, 2 LLM Agents & Versioned Legal RAG** | `18/12` | Xây `knowledge/legal_corpus.json`; triển khai **Financial Advisory Agent** (8 read-only tools + What-If + RM Call-Note Parser + Dual-Persona) và **Legal & Compliance Critic** + **B5 Guardrails** (PII-First → Multi-Turn Injection Scan → Hypothetical Quarantine → `verify_numbers()` → Pre-Approval Firewall → Server-Side Narrative Verification). | E2E chat & call-note chạy thật với `LLMGateway` (Gemini→OpenAI→Deterministic); 0% số liệu bịa; độ trễ `< 3s`/lượt; khớp Deliverable #8. |
| **Ngày 4: `D-13` Cold-Start ML & Adaptive Gates (`src/ml/` — Layer B)** | `19/12` | Triển khai Khối 3.1 (`Historical Seasonal Profile` + What-If preset), Khối 3.2 (`Cashflow Health Score` 0–100 minh bạch + kiểm tra độ nhạy `±20%`), Khối 3.3 (`Isolation Forest` thuần quá khứ + `median/MAD` fallback), cộng **Adaptive ML Interfaces/Gates** (Chế độ 2 Design) & **test bất biến P0** trên `working_capital.sqlite`; không tuyên bố AUC/hit-rate giả. | Suy luận `< 50ms`; test P0 xác nhận `50/50`, `684/684`, `R-19/R-19b` bất biến khi bật/tắt ML; 0 nhãn giả, 0 leakage, khớp §9.3C. |
| **Ngày 5: Tích hợp Frontend Team & UAT 4 Ca Demo** | `20/12` | Review & merge PR `frontend/` qua `Frontend Scope Guard`; nối Frontend với API thật (tất cả 3 lớp `A + B + C`) trên 4 ca demo (`SME0009`, `SME1091`, `SME0007`, `SME1338`), kiểm tra VI/EN, Dark/Light, Print Report. | Luồng 4 bước + Consent + What-If + Maker-Checker + Báo cáo in chạy trơn tru end-to-end trên trình duyệt. |
| **Ngày 6: Batch Test & 4 Tài liệu Kỹ thuật** | `21/12` | Chạy batch 1.350 hồ sơ + full E2E `pytest`; xuất **#7 API Spec** (từ FastAPI OpenAPI), vẽ **#6 Sequence Diagram**, hoàn thiện **#8 Prompt Engineering** & **#10 README**; đồng bộ commit hash, stack FastAPI, model LLM & xóa trang 3 trắng trong `VINfinity_BRD_v2.4.docx`. | 0 số chưa kiểm chứng; 100% code và tài liệu kỹ thuật đồng nhất tên endpoint, model, commit hash. |
| **Ngày 7–8: Đóng băng, Video Demo & Nộp bài** | `22/12 – 23/12` *(trước 20:00)* | Đóng băng commit hash nộp bài; quay **#11 Video Demo (3–5 phút)** từ đúng commit đó (che PII); xóa `deliverables/02_BRD/archive/` (`v2.3`); kiểm tra chéo đủ 11 deliverables theo `Theme Kit Map`; dry-run clean checkout & nộp `.zip` **1 lần duy nhất** trước `23:59 23/12`. | Form BTC xác nhận nộp thành công; repo sẵn sàng cho Vòng 3 (32h Hackathon). |

---

## 4. Tiêu chí Đánh giá / Chuyển hướng & Vận hành Công cụ

- **Đạt (Go):** Hoàn thành khung **API Contract (`backend/`)** & đẩy GitHub Private trong ngày `16/12`; chốt xong `src/core/` + Layer C ngày `17/12`; xong AI Flow + Legal RAG ngày `18/12`; cắm 3 ML local ngày `19/12`.
- **Điều chỉnh (Adjust):**
  - **Quy trình Tri-Agent (`D-12` — Antigravity + Codex CLI + Kiro Pro):** Vận hành đồng bộ qua [codex_bridge.ps1](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/scripts/codex_bridge.ps1) và [kiro_bridge.ps1](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/scripts/kiro_bridge.ps1) theo nguyên tắc **Single Writer / Non-Overlapping Ownership** & hiển thị thẻ `[ĐIỀU PHỐI]` rõ CLI/model từng bước:
    - **Antigravity (`Gemini 4 Neon`):** Đội trưởng / Orchestrator (chia task, giữ chân lý `docs/`, nối `backend/`, chạy `pytest`/`ruff`/`verify_practice_set.py`, Git commit/push).
    - **Codex CLI (`gpt-6.3-astra`, `--effort high/xhigh`, quota ChatGPT):** Heavy Builder cho thuật toán/ML (`src/ml/`), bài toán tính toán nặng và **Red-Team Audit Vòng 1 (`read-only`)**.
    - **Kiro Pro (`claude-opus-5.5` `2.00x` / `claude-sonnet-5.5` `1.30x`):** **Red-Team Audit Vòng 2 (`-ReadOnly`)** chéo họ mô hình (Claude soi code Gemini/GPT), module spec chặt (`knowledge/legal_corpus.json`) và đối chiếu BRD v2.4, bảo toàn credit cho Vòng 3 Hackathon 32h.
  - Nếu trong lúc code thiếu thời gian cho tính năng phụ, ưu tiên tuyệt đối **Layer A + Layer C** và 17 `Must` requirements trong BRD (`BR-01..03, 05..10, 12..14, 16..19`) trước các `Should/Could`; slot Layer B trong API vẫn giữ chuẩn schema.
- **Dừng / Đổi hướng (Kill / Pivot):** Không phát triển thêm ML re-forecast doanh thu hoặc model nặng ngoài 3 model gọn `< 3 MB` của `D-10`.
