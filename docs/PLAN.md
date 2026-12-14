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
| **Phạm vi cốt lõi (In-Scope)** | Xây dựng **CashCompass MVP** end-to-end (Analyze → Forecast → Evaluate → Recommend → Maker-Checker Approval & Use-of-Funds Draft) theo đúng `BR-01..BR-23` và `R-01..R-25` (bao gồm `R-19b` persistent-gap HKD), áp dụng **Theme Kit v1.0**, chạy chuẩn 4 tình huống demo (`SME0009`, `SME1091`, `SME0007`, và **`SME1338`**). |
| **Ngoài phạm vi (Out-of-Scope)** | Không xây hệ thống ERP/kế toán toàn diện; không train ML re-forecast doanh thu (BRD §10.1); không phê duyệt tín dụng, giải ngân hay ký hợp đồng tự động (Luật TCTD 32/2024 Điều 102(4)); không kết nối core banking/CIC/HĐĐT thật ở Vòng 2. |
| **Ràng buộc (Thời gian / Pháp lý / Nộp bài)** | • **Deadline Vòng 2:** `23:59 ngày 23/12/2026` (còn **9 ngày** kể từ `14/12`; nộp 1 lần duy nhất dạng `.zip` qua Google Form).<br>• **Webinar #2 với VPBank:** `18:30 – 20:00 ngày 14/12/2026`.<br>• **Pháp lý & Bảo vệ người dùng (Mục 6.4 & B1–B5):** Consent tách rời 2 tầng CIC (`Gate C1` + `Gate C2`), Monotonic Re-Masking / Revocation, Pre-Decision Blocking Lock (HTTP 409), PII-First Masking, SHA-256 hash-chained audit trail.<br>• **GitHub Private:** Chỉ Main Dev sửa `src/`, `backend/`, `scripts/`, `docs/`, `tests/`; thành viên khác chỉ sửa `frontend/` qua PR (`Frontend Scope Guard`). |

---

## 2. Kiến trúc Hệ thống & Thiết kế Kỹ thuật (Hybrid Deterministic-First, Human-Gated)

1. **Tầng 1 — Deterministic Financial & Policy Engine (`src/core/`):**
   - **Cashflow & Need Sizer (`R-01..R-05`):** Tính $B(k)$ 26 tuần & 13 tuần (đã đối soát **50/50**), tách bạch *factual deficit* (`max(0, -min B(k))`) với *safety buffer* (`round_1000(max(14/30 * opex, 30M))`), bổ sung đối chiếu *Cash Conversion Cycle (DSO/DIO/DPO) & WC Turnover* (BRD §9.1).
   - **Eligibility & Scoring (`R-06..R-21`):** 10 điều kiện Phụ lục A (**684/684 exact match**), nhận diện `kho_nong_san`, chấm điểm Normal (`34/36/16/14`) vs Urgent $\le 4$ ngày (`30/16/40/14`), ghép tối đa 2 sản phẩm (*Multi-Facility Residual Stacking* `R-18`) kèm checklist hợp nhất (`BR-13`), **VPBank Alternative (Mục 6.3)**, **Structural-Loss Override (`R-19`)** và **Persistent-Gap / Rollover Gate (`R-19b`)**.
   - **Checklist & Use-of-Funds Draft:** Tách giấy tờ ngân hàng tự truy xuất vs khách hàng bổ sung, tự điền dự thảo phương án sử dụng vốn & nguồn trả nợ theo Điều 102(1) Luật TCTD 32/2024 & TT 39/2016.

2. **Tầng 2 — Grounded Guardrailed AI Agent (`src/agent/`):**
   - **LLM Gateway (`src/agent/llm_gateway.py`):** **Gemini (`gemini-4-hydrogen`, `store=False`)** chính → **OpenAI (`gpt-4o-mini`)** dự phòng → **Deterministic Safety Net** (đảm bảo 100% offline resilience khi demo).
   - **8 Read-Only Tools + B5 Hardening:** Che PII trước (`mask_pii` mở rộng MST 10/13 số, STK, CCCD, email, SĐT) → quét Prompt Injection đa lượt → cách ly số người dùng tự nhập (*User Hypothetical Quarantine*) → `verify_numbers()` + bộ lọc từ ngữ duyệt vay (1 retry → fallback) → *Hard Pre-Approval Firewall* & *Server-Side Narrative Re-Verification*.

3. **Tầng 3 — Audit & Maker-Checker Governance (`backend/`):**
   - **API & Store:** Cần chốt đồng bộ với team về stack chính thức (**FastAPI** hiện tại trên `6d776d5` vs **Flask** ghi trong BRD `e872f77` — xem `O-07`).
   - Lưu lịch sử Consent 2 tầng (Gate C1/C2 + Right-to-Withdraw), `SHA-256 input_fingerprint` (Base hoặc Scenario-Pinned What-If), `SHA-256 hash-chained audit trail`, Maker $\neq$ Checker (`HTTP 403`), Comment bắt buộc khi Reject/Changes (`HTTP 409`), Pre-Decision Blocking Lock (`HTTP 409`), Monotonic Re-Masking.

4. **Tầng 4 — Giao diện Web UI (`frontend/`, chuẩn Theme Kit v1.0):**
   - Bảng màu *Deep Forest (`#063729`) + VPBank Emerald (`#009B4D`) + Crimson (`#C8102E`) + Champagne Gold (`#C99A2E`)*, song ngữ VI/EN, Dark/Light mode, in báo cáo đã duyệt, hiển thị đầy đủ bước Consent & RM Maker-Checker Gate.

---

## 3. Lộ trình Thực hiện Cá nhân (Cập nhật `14/12 – 23/12/2026`)

| Giai đoạn | Thời gian | Đầu việc & Đầu ra bắt buộc | Tiêu chuẩn hoàn thành (DoD) |
| :--- | :---: | :--- | :--- |
| **Phase 0: Khởi tạo & Guardrails** | `09/12 – 14/12` *(Xong)* | Workspace, `docs/`, GitHub Private `Frontend Scope Guard`, `llm_gateway.py` (Gemini+OpenAI), đối soát `practice_set`, tiếp nhận BRD v2.4 & Theme Kit v1.0. | `verify_practice_set.py` **50/50 & 684/684**; `pytest` **6/6 passed**; lưu trữ đủ tài liệu BRD/Theme Kit vào `deliverables/`. |
| **Phase 1: Đồng bộ Baseline & Core Engine** | `15/12 – 16/12` | Tham dự Webinar #2 (`14/12`), chốt `O-07` (FastAPI vs Flask `e872f77`), hoàn thiện `src/core/` (`R-01..R-25` incl. `R-19b`, `R-18` stacking, CCC cross-check, B1–B5 guardrails) + unit tests. | `pytest` pass 100% trên practice set, 4 ca demo (`SME0009`, `SME1091`, `SME0007`, `SME1338`) và các ca edge (`PERSISTENT_GAP`, `HTTP 409/403`). |
| **Phase 2: Backend API, Agent & Audit Chain** | `17/12 – 18/12` | Tích hợp 8 read-only tools + `verify_numbers()` + What-If `Scenario-Pinned Snapshot` + `SHA-256` hash-chain + Maker-Checker + Monotonic Revocation vào `backend/` & export OpenAPI (`07_API_Spec`). | Backend chạy E2E qua Swagger/pytest; khớp 100% với `BR-01..BR-23` và Deliverable #8 (`Prompt Engineering Doc`). |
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
