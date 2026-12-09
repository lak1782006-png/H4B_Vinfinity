> **Quy tắc làm việc (Command-Gated Updates):** Mọi bước trao đổi, giải đáp, brainstorming và thử nghiệm diễn ra trên khung chat trước. Các file trong thư mục `docs/` **chỉ được cập nhật nội dung mới khi người dùng xác nhận hợp lý và ra lệnh ghi nhận/cập nhật**.

# THEO DÕI TIẾN ĐỘ — HACK4BIZ 2026 ROUND 2 (TEAM VINFINITY)

---

## 1. Snapshot Hiện tại (Đọc 10 giây khi mở phiên chat mới)

- **Ngày cập nhật gần nhất:** `2026-12-09`
- **Giai đoạn hiện tại:** `Phase 0: Khởi tạo & Chuẩn bị Môi trường`
- **Việc ưu tiên kế tiếp:**
  1. Chốt 3 quyết định mở (`O-01` GitHub repo URL, `O-02` chọn Case 4 tự chọn, `O-03` LLM API provider).
  2. Kiểm tra cài đặt Kiro CLI local & theo dõi email kích hoạt Kiro AWS License (`lak1782006@gmail.com`).
  3. Bắt đầu **Phase 1**: Chuyển logic từ `verify_practice_set.py` thành module `src/core/` + xây pipeline feature & ML/Optimizer (`src/ml/`).
- **Chỉ số hiện tại:**
  - `practice_set` Cashflow: **50/50 (100%)** | Eligibility: **684/684 (100%)**
  - Deliverables hoàn thành: **0/11** (đã có khung `README.md` và thư mục `deliverables/`)

---

## 2. Checklist Công việc Cá nhân (Main Dev) theo Giai đoạn

### Phase 0: Khởi tạo & Chuẩn bị (`2026-12-09`)
- [x] Thu thập đầy đủ thông tin đề bài, timeline, thể lệ từ Gmail, Facebook Fanpage & Web (`2026-12-09`).
- [x] Khởi tạo bộ tài liệu quản trị `docs/` (`PLAN.md`, `PROGRESS.md`, `DECISIONS.md`) (`2026-12-09`).
- [x] Viết `scripts/inspect_demo_cases.py` phân tích 3 hồ sơ bắt buộc (`SME0009`, `SME1091`, `SME0007`) & gợi ý Case 4 (`2026-12-09`).
- [x] Viết `scripts/verify_practice_set.py` kiểm chứng 100% logic dòng tiền & Phụ lục A (`50/50` và `684/684`) (`2026-12-09`).
- [x] Tạo cầu nối điều khiển Kiro CLI `scripts/kiro_bridge.ps1` (`2026-12-09`).
- [x] Khởi tạo môi trường Python 3.12 (`pyproject.toml` + `uv sync`) và Git local (`2026-12-09`).
- [ ] Kết nối GitHub remote repo cho team VINfinity (`O-01`).
- [ ] Xác nhận cài đặt & kích hoạt Kiro AWS License (`O-05`).

### Phase 1: Core Engine & ML/Optimizer (`10/12 – 12/12/2026`)
- [ ] Triển khai `src/core/cashflow.py`, `src/core/eligibility.py`, `src/core/scoring.py`, `src/core/vpbank_alt.py`, `src/core/guardrails.py`.
- [ ] Triển khai `src/ml/features.py` (trích xuất đặc trưng từ 207k sao kê, AR/AP, báo cáo tháng), `src/ml/pain_points.py`, `src/ml/hkd_scorer.py`, `src/ml/stress_test.py`, `src/ml/blended_optimizer.py`.
- [ ] Viết bộ unit tests `tests/` bao phủ practice set, 4 tình huống demo và các edge cases.

### Phase 2: AI Agent, Prompt Doc & Backend API (`13/12 – 15/12/2026`)
- [ ] Tham dự Workshop #3 với Brand (`14/12/2026`) & cập nhật Q&A/Clarifications Log.
- [ ] Triển khai `src/agent/` (tool-calling, dual-view SME/RM, What-If chat, PII masking, anti-approval guardrails).
- [ ] Triển khai `backend/` FastAPI + audit SQLite (Consent + Human Approval) + export OpenAPI spec.
- [ ] Hoàn thiện nháp Deliverable #8 (`Prompt Engineering Document`) khớp code.

### Phase 3: Frontend UI & Human Oversight (`16/12 – 19/12/2026`)
- [ ] Khởi tạo `frontend/` (React + Vite + Tailwind + Charts).
- [ ] Dựng luồng 4 bước (Consent → Analyze/Forecast → Compare + VPBank Alt → Recommend + RM Human Approval Gate + What-If Chat).
- [ ] Tạo Wireframe/UI Mockup & Sequence Diagram đồng bộ với sản phẩm thật.

### Phase 4: E2E Testing, Docs & Video Demo (`20/12 – 22/12/2026`)
- [ ] Kiểm thử E2E trên 4 tình huống demo (`SME0009`, `SME1091`, `SME0007`, Case 4) và edge cases.
- [ ] Hoàn thiện `README.md` (Testing section với input/output/giải thích & edge cases).
- [ ] Đóng băng commit hash nộp bài, quay Video Demo 3–5 phút chạy đúng trên commit hash đó (che PII).

### Phase 5: Đóng gói & Nộp bài (`23/12/2026`)
- [ ] Kiểm tra chéo 11/11 deliverables với team (PM/BA/Dev).
- [ ] Dry-run clone sạch & chạy lại từ đầu.
- [ ] Nộp file `.zip` một lần duy nhất qua Google Form trước `23:59 23/12/2026`.

---

## 3. Bảng Theo dõi 11 Deliverables Bắt buộc (Mục 8 Đề bài)

| STT | Deliverable | Định dạng / Vị trí | Phụ trách chính | Hạn hoàn thành | Trạng thái |
| :---: | :--- | :--- | :---: | :---: | :---: |
| 1 | Project Overview (<= 10 slides, có CapEx/OpEx/ROI Mục 8.2) | `.pptx` (`deliverables/`) | PM / BA | `22/12/2026` | Chưa làm |
| 2 | Business Requirements Document (BRD — Mục 8.1) | `.docx` (`deliverables/`) | BA | `21/12/2026` | Chưa làm |
| 3 | Business Flow Diagram (As-Is & To-Be) | Image/PDF (`deliverables/`) | BA | `18/12/2026` | Chưa làm |
| 4 | Use Cases & User Stories (có case "do not borrow") | Trong BRD / riêng | BA + Dev | `18/12/2026` | Chưa làm |
| 5 | Wireframe / UI Mockup | Figma / Ảnh UI (`deliverables/`) | BA / UI / Dev | `19/12/2026` | Chưa làm |
| 6 | Sequence Diagram | Mermaid / Slides | **Main Dev** | `20/12/2026` | Chưa làm |
| 7 | API Specification | OpenAPI / MD (`deliverables/`) | **Main Dev** | `20/12/2026` | Chưa làm |
| 8 | Prompt Engineering Document (khớp 100% code) | `.md` / `.pdf` (`deliverables/`) | **Main Dev** | `21/12/2026` | Chưa làm |
| 9 | Source Code (GitHub + commit hash) | Repo GitHub | **Main Dev** | `22/12/2026` | Đang làm (Phase 0) |
| 10 | README (Setup + Testing 4 tình huống + Edge cases) | `README.md` | **Main Dev** | `22/12/2026` | Đã có khung |
| 11 | Video Demo (3–5 phút từ submitted commit hash) | `.mp4` / Link | Cả nhóm (**Dev** demo) | `22/12/2026` | Chưa làm |

---

## 4. Nhật ký Cập nhật Theo Lệnh (Changelog)

| Ngày | Hạng mục cập nhật | Chi tiết thay đổi | Ghi chú |
| :---: | :--- | :--- | :--- |
| `2026-12-09` | Khởi tạo `docs/` & Phase 0 | Tạo `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`; kiểm chứng `practice_set` 100% (`50/50`, `684/684`); dựng khung repo, môi trường `uv` và `kiro_bridge.ps1`. | Khởi tạo ban đầu |
