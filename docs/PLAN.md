> **Quy tắc làm việc (Command-Gated Updates):** Mọi bước trao đổi, giải đáp, brainstorming và thử nghiệm diễn ra trên khung chat trước. Các file trong thư mục `docs/` **chỉ được cập nhật nội dung mới khi người dùng xác nhận hợp lý và ra lệnh ghi nhận/cập nhật**.

# KẾ HOẠCH DỰ ÁN — HACK4BIZ 2026 ROUND 2 (TEAM VINFINITY — TOPIC 1)

**Ngày khởi tạo:** `2026-12-09`  
**Thư mục gốc:** `d:\05_Work_Temporary\Projects\H4B_Vinfinity`  
**Đề tài:** Topic 1 — **AI Working Capital Financing Agent** (Đối tác chiến lược: **VPBank**)  
**Vai trò cá nhân:** Main Developer (Lê Anh Khoa)

---

## 1. Mục tiêu & Ràng buộc Cốt lõi

| Hạng mục | Nội dung đã chốt |
| :--- | :--- |
| **Mục tiêu chính** | Lọt vào **Top 4** toàn cuộc thi (Top 2 của Topic 1, công bố `31/12/2026`) để tiến vào Chung kết Hackathon 32h tại BUV (`08/01–10/01/2027`). Hoàn thành đầy đủ 11 deliverables Vòng 2 với điểm cao trên cả 4 tiêu chí chấm (BA 30%, Solution Design 25%, MVP 25%, Docs & Presentation 20%). |
| **Phạm vi cốt lõi (In-Scope)** | Xây dựng **AI Working Capital Financing Agent MVP** hoàn chỉnh end-to-end (Analyze → Forecast → Evaluate → Recommend) có giao diện Web UI, áp dụng chuẩn xác 10 điều kiện ràng buộc Phụ lục A, đối chiếu phương án VPBank bắt buộc (Mục 6.3), tuân thủ 5 bảo vệ người dùng bắt buộc (Mục 6.4), chạy trơn tru 4 tình huống demo (`SME0009`, `SME1091`, `SME0007`, và Case 4 tự chọn). |
| **Ngoài phạm vi (Out-of-Scope)** | Không xây dựng hệ thống ERP/kế toán toàn diện; không thực hiện giải ngân, ký kết hợp đồng hay phê duyệt tín dụng tự động; không kết nối core banking/CIC/HĐĐT thật ở Vòng 2 (mô phỏng có cấu trúc theo dữ liệu sandbox). |
| **Ràng buộc (Thời gian / Kỹ thuật / Nộp bài)** | • **Deadline Vòng 2:** `23:59 ngày 23/12/2026` (không có live demo, chấm qua `.zip` gồm Video + GitHub commit hash + Tài liệu; **chỉ được nộp 1 lần duy nhất** qua Google Form).<br>• **Workshop #3 với Brand:** `14/12/2026`.<br>• **Tính liên tục:** Codebase Vòng 2 sẽ được dùng lại và mở rộng trực tiếp tại Vòng 3 (32h Hackathon).<br>• **Bảo mật & Tuân thủ:** Che/mã hóa PII trong prompt, log và video; không đưa dataset gốc (>100MB), tài liệu nội bộ BTC hay secret/API key lên GitHub; mọi con số khuyến nghị phải truy vết được (`trace_id`) về dữ liệu đầu vào hoặc công thức.<br>• **Phần cứng máy Dev:** Python 3.12.10, `uv 0.11.18`, Node.js v26.13.0, NVIDIA RTX 3050 6GB VRAM. |

---

## 2. Kiến trúc Hệ thống & Kịch bản Công nghệ / AI-ML

Áp dụng kiến trúc **Hybrid Neuro-Symbolic 4 Tầng** (Deterministic Core + ML/Simulation + Grounded Agentic AI + Web App) để đảm bảo **0% sai số nghiệp vụ tín dụng** nhưng vẫn phát huy tối đa giá trị AI thực chất (Solution Design 25%):

1. **Tầng 1 — Deterministic Financial & Policy Engine (`src/core/`):**
   - **Cashflow & Need Sizer:** Tính $B(k)$ 26 tuần và 13 tuần từ `tien_kha_dung_vnd` và `weekly_cashflow_forecast`; tách bạch rạch ròi **thâm hụt tiền thực tế (factual deficit: $B(k) < 0$)** với **mức đệm an toàn (safety buffer)** (14/30 chi phí vận hành tháng, tối thiểu 30 triệu VND).
   - **Appendix A Binding Rules Engine:** Kiểm tra 10 điều kiện ràng buộc từ `financing_products.csv` (đã đối soát **50/50 cashflow** và **684/684 eligibility** trên `practice_set/`).
   - **VPBank Alternative Comparator (Mục 6.3):** Với hồ sơ `thi_truong`, nếu top-1 không phải VPBank thì tự động tìm sản phẩm VPBank gần nhất (hoặc chỉ rõ điều kiện chặn gần nhất) và đề xuất điều kiện để VPBank trở thành lựa chọn tốt hơn.
   - **Circular 39/2016/TT-NHNN Checklist & Guardrail Gate:** Tách giấy tờ ngân hàng tự truy xuất (CIC, sao kê, HĐĐT) với giấy tờ SME cần bổ sung (`credit_file_items`); PII Masker (`ma_so_thue`, tên riêng, số tài khoản); chặn mọi phát ngôn khẳng định "đã duyệt vay".

2. **Tầng 2 — Kịch bản Train Model & Tối ưu hóa (`src/ml/` — chạy mượt trên RTX 3050 6GB):**
   - **Kịch bản A — Behavioral Liquidity Stress & Pain-Point Classifier (LightGBM / Hybrid):** Trích xuất đặc trưng từ 207.902 giao dịch sao kê (`bank_transactions`), 76.855 phải thu (`accounts_receivable`), 49.805 phải trả (`accounts_payable`) và 16.200 dòng `monthly_financials` (DSO drift, tỷ lệ quá hạn, tập trung khách hàng anchor, độ biến động dòng tiền, xu hướng đốt tiền vận hành). Gán nhãn khó khăn theo 16 mã `pain_points` và tính **Alternative Cashflow Health Score** cho **Hộ kinh doanh** không có báo cáo tài chính.
   - **Kịch bản B — Monte Carlo Cashflow & Repayment-Source Stress Test (NumPy/SciPy):** Mô phỏng 500–1.000 kịch bản trễ thu công nợ (+7/+14/+30 ngày) và đội chi phí (+10%) để kiểm định độ bền của **nguồn trả nợ định danh** (repayment source) trước khi khuyến nghị vay.
   - **Kịch bản C — Multi-Product Blended Financing Optimizer (SciPy / MILP):** Tối ưu phối hợp đa kênh (VD: rút `P-EXIST` trước rồi ghép `P-VPB-FACT` hoặc `P-VPB-OD-HDDT`) nhằm giảm tổng chi phí vốn hoặc xử lý các hồ sơ chỉ phủ một phần lỗ hổng, đồng thời phân biệt lỗ hổng vận hành ngắn hạn (W1–W13) và lỗ hổng trung hạn (W14–W26).

3. **Tầng 3 — Grounded Agentic AI Layer (`src/agent/`):**
   - Orchestrator gọi tool từ Tầng 1 & Tầng 2; LLM **không tự tính toán số học** mà chỉ tổng hợp giải thích dựa trên JSON đã kiểm chứng kèm `trace_id` cho từng con số.
   - Xuất **Dual-View Output**: (1) Lời khuyên dễ hiểu cho Chủ SME / Hộ kinh doanh; (2) Pre-Appraisal Brief theo chuẩn Thông tư 39/2016 cho VPBank RM.
   - Hỗ trợ **What-If Interactive Chat** (VD: *"Nếu khách hàng trả chậm thêm 14 ngày hoặc bổ sung chứng từ X thì sao?"*) với guardrails đồng bộ 100% với **Deliverable #8 (Prompt Engineering Document)**.

4. **Tầng 4 — Stack Phần mềm (`backend/` + `frontend/`):**
   - **Backend:** Python 3.12 + **FastAPI** + Pydantic v2 + SQLite (dataset read-only + local audit DB lưu lịch sử Consent & Human Review). Tự động sinh OpenAPI spec phục vụ **Deliverable #7 (API Specification)**.
   - **Frontend:** React + Vite + Tailwind CSS + Recharts (hoặc biểu đồ SVG/Canvas) thể hiện 4 bước: *Consent Gate → Cashflow & Stress Analytics → Product Comparison & VPBank Card → Recommendation, Checklist & Visible RM Human Approval Gate*.

---

## 3. Lộ trình Thực hiện Cá nhân (Main Dev — 09/12 đến 23/12/2026)

| Giai đoạn | Thời gian | Đầu việc & Đầu ra bắt buộc (Deliverables) | Tiêu chuẩn hoàn thành (DoD) |
| :--- | :---: | :--- | :--- |
| **Phase 0: Khởi tạo & Chuẩn bị** | `09/12/2026` | Cấu trúc repo, `docs/`, Git local + GitHub remote, môi trường `uv` Python 3.12, `scripts/verify_practice_set.py`, `scripts/kiro_bridge.ps1`. | `verify_practice_set.py` đạt **50/50** cashflow & **684/684** eligibility; `.venv` import đủ FastAPI/LightGBM/SciPy/Pytest; commit đầu tiên sạch. |
| **Phase 1: Core Engine & ML/Optimizer** | `10/12 – 12/12` | Hoàn thiện `src/core/` (cashflow, Appendix A, baseline + blended optimizer, VPBank alternative, PII masker, Circular 39 checklist) và `src/ml/` (LightGBM feature pipeline, HKD alternative scorer, Monte Carlo stress test). | `pytest` pass 100% trên practice set, 4 tình huống demo (`SME0009`, `SME1091`, `SME0007`, Case 4) và các edge case (nợ quá hạn, thiếu hụt cấu trúc, W14–26). |
| **Phase 2: AI Agent, Prompt Doc & Backend API** | `13/12 – 15/12` | Xây `src/agent/` (tool-calling, dual-view, What-If chat, anti-approval guardrails), viết `backend/` FastAPI endpoints (`/consent`, `/analyze`, `/evaluate`, `/recommend`, `/approve`, `/chat`), cập nhật theo **Workshop #3 với Brand (14/12)**. | API chạy local ổn định, OpenAPI spec export được thành Deliverable #7; Prompt Engineering Document v1 khớp 100% với code prompt trong `src/agent/`. |
| **Phase 3: Frontend UI & Human Oversight Flow** | `16/12 – 19/12` | Dựng `frontend/` React+Vite+Tailwind hoàn chỉnh luồng 4 bước, biểu đồ 26 tuần tách factual deficit vs buffer, bảng so sánh sản phẩm + VPBank card, màn hình Consent & RM Human Approval Gate, What-If chat. | Demo mượt trên trình duyệt cho cả 4 tình huống; mọi bảo vệ người dùng (Mục 6.4) hiển thị rõ trên UI. |
| **Phase 4: E2E Testing, Docs & Video Demo** | `20/12 – 22/12` | Test E2E toàn bộ 4 tình huống + edge cases, hoàn thiện README (Testing section), Sequence Diagram, API Spec, Prompt Engineering Doc; **chốt commit hash nộp bài** và quay **Video Demo 3–5 phút** từ đúng commit hash đó. | Video rõ nét, che PII, thể hiện đủ 4 tình huống & human approval; commit hash khớp giữa Video, README và Form. |
| **Phase 5: Đóng gói & Nộp bài** | `23/12/2026` *(trước 20:00)* | Phối hợp PM/BA kiểm tra chéo đủ **11 deliverables**, dry-run cài đặt từ clean checkout, nén `.zip` và nộp **1 lần duy nhất** trước 23:59. | Đủ 11/11 hạng mục không thiếu file, Form nộp bài xác nhận thành công. |

---

## 4. Tiêu chí Đánh giá / Chuyển hướng & Vận hành Công cụ

- **Đạt (Go):**
  - Tầng 1 đạt 100% chuẩn Phụ lục A trước ngày `11/12`.
  - MVP chạy end-to-end trên cả 4 tình huống vào ngày `19/12`, chừa 3 ngày cho kiểm thử, tài liệu và quay Video.
- **Điều chỉnh (Adjust):**
  - Nếu Kiro AWS License chưa kích hoạt trước `11/12` hoặc gặp lỗi cài đặt, tiếp tục code chính qua Antigravity + `uv`/FastAPI/Vite, không để block tiến độ; khi có license thì dùng `scripts/kiro_bridge.ps1` để gọi Kiro CLI hỗ trợ sinh test/review/spec.
  - Nếu LLM API bên ngoài bị giới hạn quota/latency khi demo, kích hoạt chế độ **Deterministic Template + Local Fallback** cho tầng giải thích nhưng giữ nguyên schema JSON và `trace_id`.
- **Dừng / Đổi hướng (Kill / Pivot):**
  - Không sa đà vào train mô hình Deep Learning nặng hay multi-agent phức tạp không làm tăng điểm (Part C nhấn mạnh độ phức tạp kỹ thuật/kích thước model không tự cộng điểm); ưu tiên độ chính xác tài chính, UX rõ ràng, Prompt Doc khớp code và câu chuyện kinh doanh sắc nét.
