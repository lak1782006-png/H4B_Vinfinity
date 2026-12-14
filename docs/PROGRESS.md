> **Quy tắc làm việc (Command-Gated Updates):** Mọi bước trao đổi, giải đáp, brainstorming và thử nghiệm diễn ra trên khung chat trước. Các file trong thư mục `docs/` **chỉ được cập nhật nội dung mới khi người dùng xác nhận hợp lý và ra lệnh ghi nhận/cập nhật**.

# THEO DÕI TIẾN ĐỘ — CASHCOMPASS (HACK4BIZ 2026 ROUND 2 — TEAM VINFINITY)

---

## 1. Snapshot Hiện tại (Đọc 10 giây khi mở phiên chat mới)

- **Ngày cập nhật gần nhất:** `2026-12-14`
- **Giai đoạn hiện tại:** `Phase 1: Đối soát BRD v2.4 & Triển khai App (Còn 9 ngày tới deadline 23/12)`
- **Việc ưu tiên kế tiếp:**
  1. Thống nhất với team **`O-07`** (baseline codebase `e872f77` Flask/JS vs `6d776d5` FastAPI/React), **`O-08`** (kéo B2–B5 vào MVP) và **`O-10`** (kiến trúc `D-10`: 3 Model ML tự train local + 3 Tuyến Phòng Thủ + Versioned Legal RAG).
  2. Chạy benchmark 3 model ML trên `working_capital.sqlite` (lấy số liệu thực CV AUC / MAE mùa vụ / Anomaly hit-rate) & hỏi Mentor 6 câu hỏi đánh đổi trong [BRD_REVIEW_AND_MENTOR_QUESTIONS.md](file:///d:/05_Work_Temporary/Projects/H4B_Vinfinity/docs/BRD_REVIEW_AND_MENTOR_QUESTIONS.md).
  3. Theo dõi Buddy xử lý **Kiro AWS License (`O-05`)** & triển khai `src/core/` + `src/ml/` + `backend/`.
- **Chỉ số hiện tại:**
  - `practice_set`: Cashflow **50/50 (100%)** | Eligibility **684/684 (100%)**
  - Unit tests hiện có (`tests/test_llm_gateway.py`): **6/6 passed**
  - Tài liệu đã vào workspace: **BRD v2.4 (32 trang)**, **Red-Team Audit B1–B5**, **Theme Kit v1.0**

---

## 2. Checklist Công việc Cá nhân (Main Dev) theo Giai đoạn

### Phase 0: Khởi tạo, Guardrails & Tiếp nhận Tài liệu (`09/12 – 14/12/2026`)
- [x] Thu thập đầy đủ thông tin đề bài, timeline, thể lệ từ Gmail, Facebook Fanpage & Web (`2026-12-09`).
- [x] Khởi tạo bộ tài liệu quản trị `docs/` (`PLAN.md`, `PROGRESS.md`, `DECISIONS.md`) (`2026-12-09`).
- [x] Viết `scripts/inspect_demo_cases.py` & `scripts/verify_practice_set.py` đạt **50/50** & **684/684** (`2026-12-09`).
- [x] Tạo & sửa lỗi cầu nối Kiro CLI `scripts/kiro_bridge.ps1` (`2026-12-09`, fix `2026-12-14`).
- [x] Khởi tạo môi trường Python 3.12 (`uv sync`: FastAPI, LightGBM, SciPy, Pytest, `google-genai`, `openai`) (`2026-12-09`, update `2026-12-14`).
- [x] Thiết lập cơ chế **GitHub Private Frontend-Only Guardrails** (`.github/CODEOWNERS`, `frontend-scope-guard.yml`, `CONTRIBUTING.md`) cho 4 thành viên (`2026-12-14`).
- [x] Triển khai **LLM Gateway** (`src/agent/llm_gateway.py`: Gemini Primary + OpenAI Fallback + Deterministic Safety Net + PII Masking) + **6/6 pytest passed** (`2026-12-14`).
- [x] Tiếp nhận, rà soát chuyên sâu và lưu trữ **BRD v2.4**, **Red-Team Audit B1–B5**, **Theme Kit v1.0** vào `deliverables/` (`2026-12-14`).
- [ ] Đẩy repo lên GitHub Private & mời 3 thành viên (kiểm tra email `ngocquanlyk20@gmail.com`).
- [ ] Nhận kích hoạt Kiro AWS License qua email / Buddy (`O-05`).

### Phase 1: Đồng bộ Baseline, Core Engine & ML Local (`15/12 – 16/12/2026`)
- [ ] Chốt với team baseline duy nhất (`O-07`), kéo B2–B5 vào MVP (`O-08`) và đồng bộ `D-10` vào BRD §10.1 (`O-10`).
- [ ] Triển khai `src/core/` theo `R-01..R-25` (bao gồm `R-19b`, `R-18` SciPy MILP blended optimizer, Monte Carlo CFaR, CCC/WC turnover, VPBank Alt, Circular 39 checklist & Use-of-Funds draft).
- [ ] Huấn luyện & kiểm định `src/ml/` (3 checkpoint local `.joblib`: Seasonal Cashflow Forecaster, Alternative Credit Risk `LightGBM` + attribution, `Isolation Forest` Anomaly Detector) + Event-driven signal worker.
- [ ] Viết bộ unit tests `tests/` bao phủ practice set, 4 ca demo (`SME0009`, `SME1091`, `SME0007`, `SME1338`) và edge cases.

### Phase 2: Backend API, 2 LLM Agents, Legal RAG & Audit Chain (`17/12 – 18/12/2026`)
- [ ] Xây `knowledge/legal_corpus.json` (Versioned Legal RAG: Luật 32/2024, TT 39/29, TT 31/2024, PDPL 91/2025, NĐ 70/2025).
- [ ] Triển khai **Financial Advisory Agent** (8 read-only tools + Multi-Tool What-If/Counterfactual + RM Call-Note Parser + Dual-Persona) và **Legal & Compliance Critic** (PII-First Masking, Multi-Turn Injection Scan, User Hypothetical Quarantine, `verify_numbers()`, Server-Side Re-Verification).
- [ ] Triển khai `backend/` endpoints (Consent C1/C2 + Right-to-Withdraw, What-If `Scenario-Pinned Snapshot`, Maker-Checker `403`/`409`, Monotonic Re-Masking, `SHA-256` hash-chain) + export OpenAPI spec.

### Phase 3: Frontend UI & Tích hợp Team (`19/12 – 20/12/2026`)
- [ ] Điều phối dev Frontend dựng UI trong `frontend/` theo Theme Kit v1.0 & review PR qua `Frontend Scope Guard`.
- [ ] Kết nối API thật & chạy mượt 4 tình huống demo trên trình duyệt (VI/EN, Dark/Light, Print Report).

### Phase 4: E2E Testing, Docs & Video Demo (`21/12 – 22/12/2026`)
- [ ] Chạy batch 1.350 hồ sơ + E2E pytest; xóa trang 3 trắng trong `VINfinity_BRD_v2.4.docx` & đồng bộ tên model/commit hash trong toàn bộ tài liệu.
- [ ] Hoàn thiện `README.md` (Testing 4 tình huống + edge cases), Sequence Diagram, API Spec, Prompt Engineering Doc.
- [ ] Đóng băng commit hash nộp bài & quay **Video Demo 3–5 phút** từ đúng commit hash đó (che PII).

### Phase 5: Đóng gói & Nộp bài (`23/12/2026`)
- [ ] Xóa/loại `deliverables/02_BRD/archive/` (`v2.3`) khỏi gói nộp; kiểm tra chéo đủ deliverables theo `Theme Kit Rollout Map`.
- [ ] Dry-run clone sạch & nộp `.zip` **1 lần duy nhất** qua Google Form trước `23:59 23/12/2026`.

---

## 3. Bảng Theo dõi Deliverables (Đối chiếu Đề bài & Theme Kit v1.0)

| STT | Deliverable (Tên chuẩn Theme Kit) | Định dạng / Vị trí | Phụ trách | Hạn | Trạng thái |
| :---: | :--- | :--- | :---: | :---: | :--- |
| 0 | Theme Kit v1.0 (`CashCompass_Unified_Document_Theme_v1.0.pdf`) | `.pdf` (`deliverables/00_Theme_Kit/`) | Team | `14/12` | **Đã có (Sẵn sàng)** |
| 1 | `VINfinity_Project Overview.pptx` (≤10 slides, có `Business Case Model.xlsx`) | `.pptx` + `.xlsx` (`deliverables/`) | PM / BA | `22/12` | Chưa tiếp nhận file vào repo |
| 2 | `VINfinity_BRD.docx` (v2.4 + xóa trang 3 trắng + đồng bộ commit/stack) | `.docx` (`deliverables/02_BRD/`) | BA + Dev review | `21/12` | **Đang hoàn thiện (~95% — đã lưu v2.4)** |
| 3 | `VINfinity_Business Flow.png` (As-Is & To-Be) | `.png` (`deliverables/`) | BA | `18/12` | Đã có hình preview trong BRD; chờ file gốc |
| 4 | `VINfinity_Use Cases and User Stories.docx` (10 UCs + 16 USs) | `.docx` (`deliverables/`) | BA + Dev | `18/12` | Đã có bảng tóm tắt trong BRD §XV; chờ file gốc |
| 5 | `VINfinity_Wireframe.pdf` | `.pdf` (`deliverables/`) | BA / UI / Dev | `19/12` | Chưa làm |
| 6 | `VINfinity_Sequence Diagram.png` | `.png` (`deliverables/`) | **Main Dev** | `20/12` | Chưa làm |
| 7 | `VINfinity_API Specification.pdf` (+ `.yaml`) | `.pdf` / OpenAPI (`deliverables/`) | **Main Dev** | `20/12` | Chưa làm |
| 8 | `VINfinity_Prompt Engineering.pdf` (khớp 100% code) | `.pdf` (`deliverables/`) | **Main Dev** | `21/12` | Chưa làm |
| 9 | Source Code (GitHub Private + commit hash) | Repo GitHub | **Main Dev** | `22/12` | **Đang làm (Phase 1 — `6d776d5`)** |
| 10 | `README.md` (Setup + Testing 4 tình huống + Edge cases) | `README.md` | **Main Dev** | `22/12` | Đã có khung |
| 11 | Video Demo (3–5 phút từ submitted commit hash) | `.mp4` | Cả nhóm (**Dev** demo) | `22/12` | Chưa làm |

---

## 4. Nhật ký Cập nhật Theo Lệnh (Changelog)

| Ngày | Hạng mục cập nhật | Chi tiết thay đổi | Ghi chú |
| :---: | :--- | :--- | :--- |
| `2026-12-09` | Khởi tạo `docs/` & Phase 0 | Tạo `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`; kiểm chứng `practice_set` 100% (`50/50`, `684/684`); dựng khung repo, môi trường `uv` và `kiro_bridge.ps1`. | Khởi tạo ban đầu |
| `2026-12-14` | Tiếp nhận BRD v2.4, Theme Kit & Cập nhật tiến độ | Lưu `VINfinity_BRD_v2.4.docx`, `archive/VINfinity_BRD_v2.3.docx`, `BRD_v2.3_RedTeam_Audit_B1_B5.md`, `CashCompass_Unified_Document_Theme_v1.0.pdf`; ghi nhận GitHub guardrails (`Frontend Scope Guard`), `llm_gateway.py` (`6/6 pytest`), thêm `docs/BRD_REVIEW_AND_MENTOR_QUESTIONS.md` và tái lập kế hoạch sprint `14/12–23/12`. | Cập nhật theo lệnh người dùng |
| `2026-12-14` | Chốt kiến trúc `D-10` (3 Tuyến Phòng Thủ + 3 Model ML Local + Legal RAG) | Cập nhật `PLAN.md`, `DECISIONS.md` (`D-10`, `O-10`), `PROGRESS.md` theo kiến trúc lai 3 tuyến phòng thủ, ranh giới tương tác `1 ↔ 2 ↔ 3`, 3 model ML tự train local (`0 đồng`) và Versioned Legal RAG thay cho fine-tune LLM. | Cập nhật theo lệnh người dùng |
