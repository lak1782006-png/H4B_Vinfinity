> **Quy tắc làm việc (Command-Gated Updates):** Mọi bước trao đổi, giải đáp, brainstorming và thử nghiệm diễn ra trên khung chat trước. Các file trong thư mục `docs/` **chỉ được cập nhật nội dung mới khi người dùng xác nhận hợp lý và ra lệnh ghi nhận/cập nhật**.

# THEO DÕI TIẾN ĐỘ — CASHCOMPASS (HACK4BIZ 2026 ROUND 2 — TEAM VINFINITY)

---

## 1. Snapshot Hiện tại (Đọc 10 giây khi mở phiên chat mới)

- **Ngày cập nhật gần nhất:** `2026-12-22`
- **Giai đoạn hiện tại:** `LiveApp đã nối FastAPI /api/v1/* (1747f9e) + hoàn tất 4 bản vá polish (45/45 pytest, 0 ruff, FE build/build:live/live.spec.mjs PASS) → Sẵn sàng gắn API key UAT Live LLM, gom deliverables #1/#2 BRD v2.9/#4/#5 và quay Video Demo #11 (Hạn 23/12)`
- **Việc ưu tiên kế tiếp:**
  1. Mời 3 thành viên (quyền Write) và bật branch ruleset **`Frontend Scope Guard`** trên `https://github.com/lak1782006-png/H4B_Vinfinity` để team Frontend làm `frontend/` song song từ Swagger `/docs`.
  2. Tích hợp PR `frontend/` (`M01–M05`, `L01–L02`), chạy `tsc --noEmit` & UAT 4 ca demo (`SME0009`, `SME1091`, `SME0007`, `SME1338`).
  3. Hoàn thiện deliverables kỹ thuật `#6 Sequence Diagram`, `#7 API Spec`, `#8 Prompt Engineering PDF`, `#10 README`, `#11 Video Demo` và đóng băng commit hash nộp bài (`23/12`).
- **Chỉ số hiện tại:**
  - `practice_set`: Cashflow **50/50 (100%)** | Eligibility **684/684 (100%)** *(chạy trực tiếp trên `src/core/`)*
  - Unit & API tests (`test_llm_gateway.py` + `test_api_contract.py` + `test_core_engine.py` + `test_agent_flow.py` + `test_ml_layer.py`): **45/45 passed** | `ruff`: **0 lỗi** | Batch 1.350 hồ sơ + ML: **8,28s (0 lỗi; khớp chuẩn BRD v2.9 Figure 1A: `FINANCE=1025, USE_EXISTING_LIMIT=130, NO_NEED=120, NOT_ELIGIBLE=50, DO_NOT_BORROW_STRUCTURAL=25, r19b=20`; `ML_WARMUP=212,9ms, ML_AVG=0,891ms, ML_MAX=2,08ms`)**
  - Repo GitHub Private: `https://github.com/lak1782006-png/H4B_Vinfinity` (nhánh `main`, `hybrid_live`)
  - Tri-Agent (`D-12`): **Antigravity** (Đội trưởng) + **Codex CLI** (`codex-cli 0.178.0`, `gpt-6.3-astra`, ChatGPT) + **Kiro Pro** (`kiro-cli 3.10.0`, `KiroProfile-us-east-1`, `claude-opus-5.5`/`claude-sonnet-5.5`) — đã nối qua `codex_bridge.ps1` & `kiro_bridge.ps1`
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
- [x] Tạo & đẩy repo lên GitHub Private (`https://github.com/lak1782006-png/H4B_Vinfinity`, nhánh `main`) (`2026-12-17`).
- [ ] Mời 3 thành viên (kiểm tra email `ngocquanlyk20@gmail.com`) & bật ruleset `Frontend Scope Guard` trên GitHub UI.
- [x] Nhận kích hoạt Kiro AWS License & đăng nhập thành công Kiro Pro (`KiroProfile-us-east-1`, `kiro-cli 3.10.0`) (`2026-12-17`, đóng `O-05` → `D-12`).

### Ngày 1 (`16/12/2026`): API Contract FastAPI (`A + B + C`) & Mở khóa GitHub cho Frontend
- [x] Chốt phân vai & chiến lược **Build mới 100% FastAPI + React** + **API-Contract-First (`D-11`)**, đóng `O-07`, `O-08`, `O-10`.
- [x] Dựng khung **`backend/`** (`schemas.py`, `mock_data.py`, `state.py`, `main.py`) đủ 11 endpoints `/api/v1/*` + Swagger `/docs` cho cả 3 lớp (`A + B + C`), chạy độc lập không cần file SQLite khi Frontend clone.
- [x] Commit khung API Contract + Frontend scaffold (`288ed99`, 16/16 pytest) và AI Flow docs (`ba4efea`), đẩy nhánh `main` lên GitHub Private (`2026-12-17`).
- [ ] Mời 3 thành viên (quyền Write) & bật branch ruleset `Frontend Scope Guard` trên GitHub UI.

### Ngày 2–4 (`17/12 – 19/12/2026`): Core Engine (`src/core/`), Kiểm soát (`C`), AI Flow (`src/agent/`) & ML Local (`src/ml/`)
- [x] Triển khai `src/core/` theo `R-01..R-25` (bao gồm `R-19b`, `R-18` SciPy MILP blended optimizer, Monte Carlo CFaR, CCC/WC turnover, VPBank Alt, Circular 39 checklist & Use-of-Funds draft) + test **50/50 & 684/684** (`2026-12-17`).
- [x] Nối `src/core/` + **Layer C** (Consent C1/C2, Right-to-Withdraw, Monotonic Re-Masking, HTTP 409 Lock, Maker-Checker HTTP 403, Audit SHA-256) thay thế phần mock trong `backend/` (`2026-12-17`).
- [x] Xây `knowledge/legal_corpus.json` (`2026.12.20-v2-audited`: Luật 32/2024 Điều 13/102(1)-(2)/102(4), TT 39/2016 + TT 29/2026 Điều 2, TT 31/2024 Điều 8/10, Luật 91/2025 Điều 9/10/20/21, NĐ 254/2026 thay NĐ 70/2025 hết hiệu lực từ `01/07/2026`, Red Lines nội bộ), `src/agent/legal_rag.py`, **Financial Advisory Agent** (`src/agent/tools.py` 8 read-only tools + `orchestrator.py` Dual-Persona + Call-Note assist) và **Legal & Compliance Critic** + B5 Guardrails (`2026-12-20`).
- [x] Triển khai `src/ml/` theo kiến trúc **`D-13` (Unified Cold-Start → Adaptive ML Lifecycle, tuân thủ BRD v2.9 §9.3C)**: `gates.py` (Data Sufficiency & Champion–Challenger Gates), `seasonal_profile.py` (thuần lịch sử `monthly_financials`), `cashflow_health.py` (thang `0–100`, 4 chỉ số SoR, độ nhạy `±20%`, 0 SHAP giả), `anomaly_screener.py` (`robust_mad` mặc định + `isolation_forest` lazy-import thuần quá khứ), `pipeline.py` cắm vào `backend/main.py` (`0.3.0-agent-ml-live`) & kiểm định bất biến `P0` (`2026-12-20`).

### Ngày 5 (`20/12 – 21/12/2026`): Tích hợp Frontend Team & UAT 4 Ca Demo
- [x] Merge sạch `origin/feat/frontend-cashcompass-v3-2-ui` (`1e589c1`, 102 files sạch `Frontend Scope Guard`), đồng bộ fixture ML (`-14,8%`, Health `66,1/66,1/57,0/73,6`, `SME1338` anomaly `0,513` rút vốn chủ `0,26 tỷ`) & nhãn `SME1338` (`r19b_flag=False`), kiểm chứng `typecheck` / `test:data` / `test:workflow` / `build` / `build:live` (`2026-12-21`).
- [x] Nối `LiveApp.tsx` trực tiếp với FastAPI `0.3.0-agent-ml-live` (`/api/v1/*`, commit `1747f9e`), xoá `openapi.ts` thừa, sửa `test:e2e` dùng `-c playwright.config.mjs` và kiểm chứng đủ 11 endpoints + `live.spec.mjs` (`2026-12-22`). *(UAT Live LLM với API key & Video Demo theo dõi ở Ngày 6–8.)*

### Ngày 6–8 (`21/12 – 23/12/2026`): E2E Testing, Docs, Video Demo & Nộp bài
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
| 3 | `VINfinity_Business Flow` (As-Is & To-Be, Engine-Led v3.2) | `.docx` / `.pdf` / `.png` / `.svg` (`deliverables/03_Business_Flow/`) | BA | `18/12` | **Đã có bản chuẩn Engine-Led v3.2 (`2026-12-21`, khớp 6/6 SHA-256)** |
| 4 | `VINfinity_Use Cases and User Stories.docx` (10 UCs + 16 USs) | `.docx` (`deliverables/`) | BA + Dev | `18/12` | Đã có bảng tóm tắt trong BRD §XV; chờ file gốc |
| 5 | `VINfinity_Wireframe.pdf` | `.pdf` (`deliverables/`) | BA / UI / Dev | `19/12` | Chưa làm |
| 6 | `VINfinity_Sequence Diagram.png` | `.png` / `.svg` / `.mmd` (`deliverables/06_Sequence_Diagram/`) | **Main Dev** | `20/12` | **Đã có bản v1 (`2026-12-20`)** |
| 7 | `VINfinity_API Specification.pdf` (+ `.json` / `.yaml`) | `.pdf` / OpenAPI (`deliverables/07_API_Specification/`) | **Main Dev** | `20/12` | **Đã có bản v1 (`2026-12-20` — 11 endpoints / 40 schemas)** |
| 8 | `VINfinity_Prompt Engineering.pdf` (khớp code `cashcompass-prompt-v1.0`) | `.pdf` (`deliverables/08_Prompt_Engineering/`) | **Main Dev** | `21/12` | **Đã có bản v1 (`2026-12-20` — SHA-256 `7c8bfd3f...`)** |
| 9 | Source Code (GitHub Private + commit hash) | Repo GitHub | **Main Dev** + Team UI | `22/12` | **Sẵn sàng (Core + Layer C + AI Flow/Legal RAG + D-13 Cold-Start ML + D-14 Next-Step Playbook + Frontend V3.2 merged + LiveApp `/api/v1/*` — 50/50, 684/684, 45/45 pytest, 0 ruff, FE build/build:live/typecheck/tests/`live.spec.mjs` PASS)** |
| 10 | `README.md` (Setup + Testing 4 tình huống + Edge cases) | `README.md` | **Main Dev** | `22/12` | **Đã có bản v1 (`2026-12-20`)** |
| 11 | Video Demo (3–5 phút từ submitted commit hash) | `.mp4` | Cả nhóm (**Dev** demo) | `22/12` | Chưa làm |

---

## 4. Nhật ký Cập nhật Theo Lệnh (Changelog)

| Ngày | Hạng mục cập nhật | Chi tiết thay đổi | Ghi chú |
| :---: | :--- | :--- | :--- |
| `2026-12-09` | Khởi tạo `docs/` & Phase 0 | Tạo `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`; kiểm chứng `practice_set` 100% (`50/50`, `684/684`); dựng khung repo, môi trường `uv` và `kiro_bridge.ps1`. | Khởi tạo ban đầu |
| `2026-12-14` | Tiếp nhận BRD v2.4, Theme Kit & Cập nhật tiến độ | Lưu `VINfinity_BRD_v2.4.docx`, `archive/VINfinity_BRD_v2.3.docx`, `BRD_v2.3_RedTeam_Audit_B1_B5.md`, `CashCompass_Unified_Document_Theme_v1.0.pdf`; ghi nhận GitHub guardrails (`Frontend Scope Guard`), `llm_gateway.py` (`6/6 pytest`), thêm `docs/BRD_REVIEW_AND_MENTOR_QUESTIONS.md` và tái lập kế hoạch sprint `14/12–23/12`. | Cập nhật theo lệnh người dùng |
| `2026-12-14` | Chốt kiến trúc `D-10` (3 Tuyến Phòng Thủ + 3 Model ML Local + Legal RAG) | Cập nhật `PLAN.md`, `DECISIONS.md` (`D-10`, `O-10`), `PROGRESS.md` theo kiến trúc lai 3 tuyến phòng thủ, ranh giới tương tác `1 ↔ 2 ↔ 3`, 3 model ML tự train local (`0 đồng`) và Versioned Legal RAG thay cho fine-tune LLM. | Cập nhật theo lệnh người dùng |
| `2026-12-16` | Chốt `D-11` (Build mới 100% + API-Contract-First) & Bước 1 `backend/` | Đóng `O-07/O-08/O-10` (`D-11`), cập nhật lộ trình 7 ngày (`16/12–23/12`), dựng khung API Contract FastAPI (`schemas.py`, `mock_data.py`, `state.py`, `main.py`) đủ 11 endpoints `/api/v1/*` + tests cho cả 3 lớp `A + B + C`. | Cập nhật theo lệnh người dùng |
| `2026-12-17` | Đẩy repo lên GitHub Private | Commit khung API Contract + Frontend scaffold (`288ed99`, 16/16 pytest) và AI Flow docs/webinar (`ba4efea`); tạo Private repo `lak1782006-png/H4B_Vinfinity` & push `main` lên `origin/main`. | Cập nhật theo lệnh người dùng |
| `2026-12-17` | Hoàn thành Ngày 2: Lõi `src/core/` (A) + nối `backend/` (C) | Triển khai `src/core/` (`params.py`, `data_loader.py`, `fallback_fixtures.py`, `cashflow.py`, `policy.py`, `governance.py`), nối `backend/` sang `hybrid_live`, bổ sung `tests/test_core_engine.py` (**50/50**, **684/684**, **23/23 pytest**, **0 lỗi ruff**, batch 1.350 hồ sơ 6,30s). | Cập nhật theo lệnh người dùng |
| `2026-12-17` | Kích hoạt Kiro Pro (đóng `O-05`) & chốt luồng Tri-Agent `D-12` | Đăng nhập thành công Kiro Pro (`kiro-cli 3.10.0`, `KiroProfile-us-east-1`) và Codex CLI (`codex-cli 0.178.0`, `gpt-6.3-astra`); tạo `scripts/codex_bridge.ps1` + nâng cấp `scripts/kiro_bridge.ps1`, chốt điều phối Tri-Agent `D-12` (Antigravity + Codex `gpt-6.3-astra` + Kiro `claude-opus-5.5`/`sonnet-5.5`). | Cập nhật theo lệnh người dùng |
| `2026-12-18` | Chốt `D-13`, đồng bộ Engine/API với BRD v2.9 / BF v3.2 / D04 & vá Tri-Agent Red-Team | Ghi nhận `D-13` (Cold-Start → Adaptive ML) + `O-11/O-12` vào `DECISIONS.md`/`PLAN.md`/`docs/ai_flow/*`; căn chỉnh `src/core/` (`R-02` half-up, `R-05` calendar, `R-11..R-19b`, 7 outcomes, `invoice_id`/`bill_id` What-If) và `backend/`/`cashcompassApi.ts` khớp 100% BRD v2.9; chạy Tri-Agent Red-Team Audit (`Codex gpt-6.3-astra` + `Kiro claude-opus-5.5`) và vá toàn bộ P0/P1 (SLA fail-closed + chặn backdate, chống lộ pre-approval, cổng R-19b pre-submit, `verify_numbers` phân lớp đơn vị, firewall duyệt vay, What-If ledger đồng bộ) (**50/50**, **684/684**, **30/30 pytest**, **0 lỗi ruff**, batch 1.350 hồ sơ **5,67s** khớp 100% `1025/130/120/50/25/r19b=20`). | Cập nhật theo lệnh người dùng |
| `2026-12-20` | Hoàn thành Ngày 3 (AI Flow + Legal RAG), Ngày 4 (`D-13` Cold-Start ML) & vá Tri-Agent D-12 | Xây `knowledge/legal_corpus.json` (`2026.12.20-v2-audited`), `src/agent/legal_rag.py`, `tools.py` (8 read-only tools), `orchestrator.py` (Advisory + Critic), `src/ml/` (`gates.py`, `seasonal_profile.py`, `cashflow_health.py`, `anomaly_screener.py`, `pipeline.py`), nối `backend/main.py` (`0.3.0-agent-ml-live`), `backend/schemas.py`, `src/core/governance.py` (`trusted_doc_ids`), `cashcompassApi.ts` và thêm `test_agent_flow.py`/`test_ml_layer.py`. Vá toàn bộ P0/P1/P2 từ **Codex CLI (`gpt-6.3-astra`)** & **Kiro Pro (`claude-sonnet-5.5`)** (cách ly SME pre-/post-approval, RAROC đệ quy, exact `doc_id` exemption, cutoff ngày quá khứ trên SQLite `mode=ro`, bỏ phụ thuộc 26w khỏi mùa vụ, lọc cáo buộc gian lận/giả mạo + giữ disclaimer phủ định, hiệu đính Luật 32/2024 Điều 102(4), TT 29/2026 Điều 2, PDPL 91/2025 Điều 9/10/20/21, NĐ 254/2026 thay NĐ 70/2025). Kiểm chứng: **50/50**, **684/684**, **41/41 pytest (6,08s)**, **0 lỗi ruff**, batch 1.350 hồ sơ **8,28s** (`ML_AVG=0,891ms, ML_MAX=2,08ms`, khớp `1025/130/120/50/25/r19b=20`). | Cập nhật theo lệnh người dùng |
| `2026-12-20` | Hoàn thành bộ tài liệu kỹ thuật `#6`, `#7`, `#8`, `#10` & Prompt Versioning | Tách prompt LLM trong `orchestrator.py` thành hằng số có phiên bản (`cashcompass-prompt-v1.0`, `PROMPT_TEMPLATE_SHA256=7c8bfd3f...`, ghi vào audit `AI_CHAT_ANSWERED`). Viết 3 script sinh tự động (`build_api_spec.py` → 11 endpoints / 40 schemas JSON+YAML+PDF; `build_sequence_diagram.py` → SVG+PNG+MMD 4 luồng; `build_prompt_engineering_doc.py` → PDF trích thẳng từ code). Làm mới `README.md` & `.env.example` bằng số liệu in trực tiếp từ API thật. Đồng bộ qua **Tri-Agent (`Codex gpt-6.3-astra` + `Kiro claude-sonnet-5.5`)**: `app.version=0.3.0-agent-ml-live`, guard tiền phê duyệt ở đầu `/call-note`, PDPL/A05 & `store=False`, NĐ 254/2026 thay NĐ 70/2025. Kiểm chứng: **50/50**, **684/684**, **42/42 pytest (6,27s)**, **0 lỗi ruff**. | Cập nhật theo lệnh người dùng |
| `2026-12-21` | Tiếp nhận Deliverable `#3` (Engine-Led v3.2) & kiểm tra Vercel V3.1 | Giải nén & đối soát khớp **6/6 SHA-256** gói `CashCompass_D03_Engine_Led_Workflow_Package.zip` vào `deliverables/03_Business_Flow/` (`.docx/.pdf/.png/.svg`) và log nội bộ vào `docs/D03_Workflow_Alignment_Verification.md` (58/1.073 đoạn tinh chỉnh luồng *Engine proposes → AI explains → RM verifies → Checker authorizes → Owner elects*; 0 thay đổi công thức/luật). Kiểm tra trực tiếp `https://cashcompass-v3-1.vercel.app/` (0 lỗi console, đủ Overview / Self-Try / Guided Tour / Phone 4 tab / RM-Checker 6 bước / VI-EN / Dark-Light) và ghi nhận 4 điểm cần đồng bộ trước khi quay video: (1) Vercel V3.1 chạy Offline Mock Adapter thuần, (2) fixture ML UI (`-8%`, Health `71/68/34/62`) lệch Backend SQLite thật (`-14,8%`, Health `66,1/66,1/57,0/73,6`), (3) nhãn `SME1338` trên UI ghi `R-19b` trong khi thực tế hồi phục W4 (`r19b_flag=False`), (4) GitHub đã có V3.2 (`1e589c1`) mới hơn bản Vercel V3.1. *(Chưa push/merge theo lệnh.)* | Cập nhật theo lệnh người dùng |
| `2026-12-21` | Merge Frontend V3.2, đồng bộ ML/D03 parity & push `origin/main` | Đẩy `main` (`6260e81`: `0fce07d` + `458a249` + D03) lên `origin/main`. Merge sạch `origin/feat/frontend-cashcompass-v3-2-ui` (`1e589c1`, 0 file ngoài `frontend/`, giữ cả optional fields D-13/Critic lẫn `buildHeaders`/`requestJson`/`role` trên `cashcompassApi.ts`). Đồng bộ `mockAdapter.ts` & `taskGuidance.ts` với số SQLite thật (`-14,8%`, Health `66,1/66,1/57,0/73,6`, `risk_score` chuẩn `0..1`, `SME1338` anomaly `0,513` rút vốn chủ `0,26 tỷ`, `SME1338` `r19b_flag=False`). Thêm `frontend/dist-live/` vào `.gitignore` và `.gitattributes` giữ LF cho `cases.json`. Cập nhật `README.md`. Kiểm chứng: Backend **50/50**, **684/684**, **42/42 pytest**, **0 ruff**; Frontend `typecheck` / `test:data` / `test:workflow` / `build` / `build:live` **PASS**. | Cập nhật theo lệnh người dùng |
| `2026-12-21` | Chốt `D-14`: Capability *Decision-Robust Next-Step Playbook* & Vá trạng thái Pre-Approval SME | Theo đồng thuận Tri-Agent `D-12` (`8,8/10`: Codex `9,4`, Antigravity `8,8`, Kiro `8,2`), tạo `docs/ai_flow/05_NEXT_STEP_CAPABILITY_AND_DEMO_SCRIPT.md` (định vị *Beyond Prediction, Towards Action* + kịch bản 4 ca demo `SME1338`, `SME1091`, `SME0007`, `SME0009`) và `src/agent/next_steps.py` (`build_next_step_playbook`, `summarize_rejection_reasons` thuần tất định, không số tự do, cách ly SME pre-/post-approval). Vá lỗi P0 câu trạng thái `REJECTED`/`CHANGES_REQUESTED`/`CONSENT_WITHDRAWN` trong fallback `pre_approval_sme=True` tại `src/agent/orchestrator.py` (giữ nguyên prompt constants); nối vào `src/agent/tools.py` (giữ `8` tools) và `backend/main.py` (`trace.next_step_playbook` chỉ khi `pre_approval_sme=False`). Thêm 2 test hồi quy vào `tests/test_agent_flow.py`. Kiểm chứng: **50/50**, **684/684**, **44/44 pytest (7,27s)**, **0 ruff**, `PROMPT_TEMPLATE_SHA256=7c8bfd3f...`, `11` `/api/v1/*` paths / `40` schemas. | Cập nhật theo lệnh người dùng |
| `2026-12-22` | Nối LiveApp FastAPI (`/api/v1/*`), vá 4 điểm polish & kiểm chứng E2E | Ghi nhận commit `1747f9e` (`LiveApp.tsx` nối FastAPI `/api/v1/*`, CORS Vercel/localhost) và hoàn tất 4 bản vá: (1) nới regex `parse_call_note_assisted` trong `src/agent/orchestrator.py` hỗ trợ cụm tự nhiên có dấu/không dấu (`gia hạn hóa đơn ... thêm 15 ngày`, `chậm/cham 2 tuần/tuan`) kèm test hồi quy trong `tests/test_agent_flow.py`; (2) truyền `?role=` vào `cashcompassApi.parseCallNote` & `LiveApp.tsx`; (3) sửa `test:baseline`/`test:e2e` trong `frontend/package.json` dùng `-c playwright.config.mjs`; (4) cập nhật ghi chú `README.md` & xoá `frontend/src/api/openapi.ts` thừa. Kiểm chứng: **50/50**, **684/684**, **45/45 pytest**, **0 ruff**, `PROMPT_TEMPLATE_SHA256=7c8bfd3f...`, FE `typecheck`/`test:data`/`test:workflow`/`build`/`build:live`/`live.spec.mjs` **PASS**. | Cập nhật theo lệnh người dùng |
