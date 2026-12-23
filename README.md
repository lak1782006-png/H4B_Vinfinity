# CashCompass — AI Working Capital Financing Agent (Hack4Biz 2026 Round 2 · Team VINfinity)

*"Know the gap early. Fund it right, or don't borrow."*

CashCompass is an explainable, governance-first Working Capital Financing Agent for Vietnamese SMEs and Household Businesses (HKD), built for **VPBank Hack4Biz 2026 Round 2 (Topic 1)**.

> **Live Full-Stack Web App (R95 + Live FastAPI + Gemini 3.5 + Trợ lý AI & CSKH):** https://h4-b-vinfinity.vercel.app/  
> *Backend API Swagger (`/docs` · Health): https://cashcompass-api.onrender.com/docs · https://cashcompass-api.onrender.com/api/v1/health — Render Free Tier spins down after ~15 min of inactivity (~30–50s wake-up); the web app runs seamlessly offline during cold starts and auto-switches to live FastAPI once awake. To upgrade the visual UI in future iterations (`R88+`), simply replace `frontend/demo/CashCompass_Latest_Demo.html` and push to `main`.*

---

## 1. Architecture Overview (3 Layers: A + B + C · `D-13`)

| Layer | Modules | Responsibilities |
| :--- | :--- | :--- |
| **Layer A — Deterministic Financial Core** | `src/core/` (`cashflow.py`, `policy.py`, `params.py`, `governance.py`, `data_loader.py`) | 26-week cashflow `B(k)` (Decimal `ROUND_HALF_UP`), 10 Appendix A eligibility rules, `R-11..R-19b`, exact **7** outcomes (`R-19b` as pre-submit gate), `R-18` SciPy MILP blended optimizer, Monte Carlo CFaR (`P50/P90/P95`), What-If scaling with `invoice_id`/`bill_id`. |
| **Layer B — `D-13` Cold-Start ML & AI Flow** | `src/ml/` (`gates.py`, `seasonal_profile.py`, `cashflow_health.py`, `anomaly_screener.py`, `pipeline.py`) + `src/agent/` (`llm_gateway.py`, `legal_rag.py`, `tools.py`, `orchestrator.py`) + `knowledge/legal_corpus.json` | **ML (`§9.3C` compliant):** historical 12m industry seasonal profile (no `B(k)` overwrite), transparent `0–100` Cashflow Health Score (0% CIC/BCTC/fake SHAP), past-only anomaly screener (`robust_mad` default / `isolation_forest` optional), Data Sufficiency & Champion–Challenger Gates.<br>**AI Flow:** 8 read-only tools + Versioned Legal RAG (`2026.12.20-v2-audited`) + 2-role Orchestrator (Financial Advisory + fail-closed Legal & Compliance Critic) with versioned prompt hash (`cashcompass-prompt-v1.0`). |
| **Layer C — Governance & Controls (B1–B5)** | `backend/` (`main.py`, `schemas.py`, `state.py`) | Unbundled Consent (`customer_data`, `cic_app_c1`, `cic_legal_c2`), Right-to-Withdraw & Monotonic Re-Masking, Maker ≠ Checker (`HTTP 403`), Pre-Decision Blocking Locks (`HTTP 409`: SLA `AC-08-03`, fingerprint, R-19b, `AC-08-01b` comment), PII-First Masking, `verify_numbers()`, SHA-256 hash-chained audit trail. |
| **Frontend UI** | `frontend/` | React/Vite TypeScript client ([cashcompassApi.ts](frontend/src/api/cashcompassApi.ts)) targeting the FastAPI contract (`/docs`). |

> **P0 Invariance:** Toggling or removing `src/ml/` never alters `B(k)`, deficit, need, eligibility, `R-19`, or `R-19b`.

---

## 2. Quick Setup (Reproducible via `uv`)

### Prerequisites
- Python `>=3.12` and `uv` (`https://docs.astral.sh/uv/`)
- Optional: official dataset placed at (gitignored per `D-05`):
  `H4B S1_Round 2_Topic 1_dataset/ai-working-capital-financing/data/working_capital.sqlite`
  *(If absent, the API automatically serves the 4 mandatory demo cases via `src/core/fallback_fixtures.py`.)*

### Install Dependencies & Configure `.env`
```powershell
uv sync
Copy-Item .env.example .env
```

Environment variables (see [.env.example](.env.example)):

| Variable | Default / Example | Purpose |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | *(empty)* | Primary LLM provider (no provider-side conversation storage, `store=False`, via `google-genai` Interactions API). |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Primary Gemini model name. |
| `OPENAI_API_KEY` | *(empty)* | Fallback LLM provider when Gemini is unavailable/missing. |
| `OPENAI_MODEL` | `gpt-4o-mini` | Fallback OpenAI model name. |
| `LLM_TIMEOUT_SECONDS` | `25` | Per-call timeout for external LLM requests. |
| `LLM_MAX_RETRIES` | `1` | Retry count per provider before falling back. |
| `CASHCOMPASS_LLM_MODE` | `auto` | Set `deterministic` to skip external LLM calls completely (offline demo / CI). |
| `CASHCOMPASS_ANOMALY_METHOD` | `robust_mad` | Past-only anomaly screener (`robust_mad` default pending PO `O-11`, or `isolation_forest`). |
| `RATE_LIMIT_PER_MIN` | `120` | Sliding 60s per-IP rate limit on `/api/v1/*` (`HTTP 429`). |

### Run the FastAPI Server
```powershell
.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```
- Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/api/v1/health` (`version: 0.3.0-agent-ml-live`, `contract_mode: hybrid_live`, **12** `/api/v1/*` routes)

### Run & Build the Frontend (React/Vite V3.2)
```powershell
cd frontend
npm ci
npm run dev          # http://127.0.0.1:5173 (offline interactive demo + tour)
npm run typecheck    # tsc --noEmit
npm run test:data    # 104 audit rows + SHA-256 fixture hash
npm run test:workflow
npm run build        # production demo bundle -> frontend/dist/
npm run build:live   # API-only bundle (no mocks) -> frontend/dist-live/
```
*(Note: The main V3.2 UI (`#overview`, `#/demo`, `#/rm`, `#/forecast`, `#/advice`) connects live-first to FastAPI `/api/v1/*` via `frontend/src/api/liveBridge.ts` + `frontend/src/api/cashcompassApi.ts` and falls back gracefully offline when no backend is reachable — no separate `Live API` tab required. `npm run build:live` still outputs the mock-free `dist-live/` bundle from `LiveApp.tsx`. For 24/7 cloud hosting, deploy the backend via `render.yaml` + `requirements.txt` on Render and set `VITE_API_BASE_URL` on Vercel.)*

---

## 3. Verification Commands

```powershell
# Official practice set parity (requires working_capital.sqlite)
.venv\Scripts\python.exe scripts\verify_practice_set.py
# Expected: Cashflow 50/50 passed | Eligibility 684/684 passed

# Automated unit, contract, AI flow, and ML invariance test suite
.venv\Scripts\python.exe -m pytest -q

# Lint check
.venv\Scripts\ruff.exe check src backend tests scripts
```

Regenerate technical deliverables directly from live code:
```powershell
.venv\Scripts\python.exe scripts\build_api_spec.py
.venv\Scripts\python.exe scripts\build_sequence_diagram.py
.venv\Scripts\python.exe scripts\build_prompt_engineering_doc.py
```

---

## 4. Testing & Demonstration Situations (Live API Output · `role=rm`)

Numbers below are printed directly from `GET /api/v1/cases/{sme_id}/analyze?role=rm` and `POST /api/v1/cases/{sme_id}/what-if` on `working_capital.sqlite` (`reference_date = 2026-12-03`):

| Case | Need w/ Buffer (VND) | Min Week / Recovery | Need Date (Days) | Outcome | Primary Product | Lead / Rate / Est. Cost (VND) | VPBank Alt (Break-Even RM) | Cashflow Health |
| :--- | :---: | :---: | :---: | :--- | :--- | :---: | :---: | :---: |
| **`SME0009`** *(Market Scope, FMCG)* | `5,306,000,000` | W4 / W21 | `2026-12-25` (`22d`) | `FINANCE` | `P-MB-WC` | `10d` / `10.36%` / `229,195,941` | `P-VPB-REV` (`9.77%` RM-only) | `66.1` |
| **`SME1091`** *(VPBank-Only, CIC 2)* | `4,035,000,000` | W4 / W11 | `2026-12-19` (`16d`) | `FINANCE` | `P-VPB-FACT` | `4d` / `13.7%` / `97,923,370` | — | `66.1` |
| **`SME0007`** *(Structural Loss, R-19)* | `3,349,000,000` | W26 / `None` | `2026-12-10` (`7d`) | `DO_NOT_BORROW_STRUCTURAL` | — | — | — | `57.0` |
| **`SME1338`** *(HKD, Urgent 2d)* | `368,000,000` | W1 / W4 | `2026-12-05` (`2d`) | `FINANCE` | `P-VPB-OD-HDDT` | `2d` / `20.4%` / `4,730,564` | — | `73.6` |

### Verified What-If Scenarios (`POST /api/v1/cases/{sme_id}/what-if`)
- **`SME1091` aggregate AR delay `+2 weeks` (`ar_delay_weeks: 2`):** `4,035,000,000` → `8,001,000,000` VND, `need_date = 2026-12-03`, `FINANCE` → `PARTIAL_PLUS_OWNER`.
- **`SME1338` single AP bill extension (`bill_id: "AP-SME1338-0037", supplier_extension_days: 15`):** `368,000,000` → `352,000,000` VND, `need_date = 2026-12-20`, `FINANCE` → `FINANCE`.
- **`SME0009` industry seasonal preset (`revenue_shock_pct: -14.8`):** `5,306,000,000` → `7,784,000,000` VND, `need_date = 2026-12-25`, `FINANCE` → `FINANCE`.

### Key Edge Cases & Security Controls
- **R-19b Pre-Submit Gate (`HTTP 409`):** Cases with `r19b_flag=True` (20 cases across the 1,350 portfolio) cannot be submitted or approved without `r19b_a01_verified=true`.
- **SLA Hard Lock `AC-08-03` (`HTTP 409`):** Approval requires `review_date + lead_days <= need_date` with zero override bypass (e.g., `SME1338` on `2026-12-03` + `2d` = `2026-12-05` passes; `2026-12-04` is blocked). Backdated `review_date < reference_date` returns `HTTP 409`.
- **Segregation of Duties (`HTTP 403`):** `maker_id == checker_id` (NFKC/zero-width/casefold normalized) is rejected.
- **Consent Withdrawal & Re-Masking:** Revoking `customer_data` or `cic_app_c1` immediately sets `advice_visible=false`, increments `authority_generation`, and clears idempotency cache; re-granting consent alone never revives a prior approval.
- **IDOR & Cross-Tenant Chat Isolation:** `X-Actor-SME-ID` mismatch or blank header returns `HTTP 403` (`IDOR_CROSS_TENANT_BLOCKED`); referencing another `SME\d{4}` inside `/chat` is blocked.
- **Pre-Approval SME & RAROC Firewalls:** Before Checker approval, `role=sme` receives `decision=None`, blocked credit tools, `HTTP 403` on `/what-if` and `/call-note`, and zero external LLM exposure on `/chat` and `/call-note`. After approval, `break_even_rate_pct` (`9.77%` on `SME0009`) and RM-only anomaly flags remain stripped for `role=sme`.
- **Zero-SQLite Fallback Mode:** If `working_capital.sqlite` is missing, `/api/v1/cases` and `/analyze` serve the 4 verified demo cases from `src/core/fallback_fixtures.py` while `anomaly_detector` honestly reports `status: "not_deployed"`.

---

## 5. Assumptions & Limitations
- **Cold-Start Data Window (`D-13`):** The Round-2 dataset provides 12 months of history and 0 independent `90+ DPD` default labels. ML models stay in transparent Cold-Start mode; Adaptive ML gates require `>=24` months (seasonal) or `>=18` months & `>=500` independent `90+ DPD` labels (credit risk).
- **Simulated Identity & Clock (`O-12`):** `X-Actor-SME-ID` header and dataset-anchored `reference_date` are Round-2 demo simulations; production deployment requires JWT/SSO authentication and a server-side business clock.
- **PDPL & Cross-Border LLM Processing:** Under Law 91/2025/QH15 (Art. 9/10 unbundled consent & withdrawal; Art. 20/21 cross-border transfer & processing impact assessment), production calls to external LLM processors (Gemini/OpenAI) require customer consent and formal DPIA/TIA filing with Department A05 (Ministry of Public Security). `store=False` disables stored conversation state on Gemini but does not replace contractual/regulatory controls.
- **Human-in-the-Loop (Risk-Based HITL · BRD v3.0 / BF v3.3):** Under the target governance model, low-risk **Standard** VPBank advice (CIC-1, `0` OD, `≤ VND 5bn`, `>3d` slack, exact `r0` baseline) uses RM explicit authorization with mandatory post-release QA sampling (`checker_bypassed_by_policy`), while **Enhanced**-risk advice (Market scope, CIC `≥ 2`, `> VND 5bn`, `R-19`/`R-19b`, urgent/flags) requires independent 4-eyes Checker approval. The current sandbox enforces 4-eyes approval by default with Option A risk-tier labels in the UI. CashCompass only records advice-release decisions and never approves loans, commits interest rates, or disburses funds automatically; Maker ≠ Checker supports Law 32/2024 Art. 102(4).
- **Legal Corpus Versioning:** Provisions in [knowledge/legal_corpus.json](knowledge/legal_corpus.json) (`2026.12.20-v2-audited`) filter by `effective_from`/`effective_to` (including Decree 254/2026, which replaces Decree 70/2025 from `2026-07-01`).

---

## 6. Technical Deliverables Map

| # | Deliverable | Location |
| :---: | :--- | :--- |
| **#2** | Business Requirements Document (`BRD v3.0`) | [VINfinity_BRD_FINAL.docx](deliverables/02_BRD/VINfinity_BRD_FINAL.docx) |
| **#3** | Business Flow (As-Is & To-Be, Risk-Based HITL `v3.3`) | [VINfinity_Business Flow.pdf](deliverables/03_Business_Flow/VINfinity_Business%20Flow.pdf) · [.docx](deliverables/03_Business_Flow/VINfinity_Business%20Flow.docx) · [As-Is.png](deliverables/03_Business_Flow/VINfinity_Business%20Flow_As-Is.png) · [To-Be.png](deliverables/03_Business_Flow/VINfinity_Business%20Flow_To-Be.png) · [Combined.png](deliverables/03_Business_Flow/VINfinity_Business%20Flow_Combined.png) |
| **#6** | Sequence Diagram (4 core flows) | [VINfinity_Sequence Diagram.png](deliverables/06_Sequence_Diagram/VINfinity_Sequence%20Diagram.png) · [.svg](deliverables/06_Sequence_Diagram/VINfinity_Sequence%20Diagram.svg) · [.mmd](deliverables/06_Sequence_Diagram/VINfinity_Sequence%20Diagram.mmd) |
| **#7** | API Specification (OpenAPI, 12 endpoints / 44 schemas) | [VINfinity_API Specification.pdf](deliverables/07_API_Specification/VINfinity_API%20Specification.pdf) · [.openapi.json](deliverables/07_API_Specification/VINfinity_API_Specification.openapi.json) · [.openapi.yaml](deliverables/07_API_Specification/VINfinity_API_Specification.openapi.yaml) |
| **#8** | Prompt Engineering & Guardrails (`cashcompass-prompt-v1.0`) | [VINfinity_Prompt Engineering.pdf](deliverables/08_Prompt_Engineering/VINfinity_Prompt%20Engineering.pdf) |
| **#10** | Repository README | [README.md](README.md) |

---

## 7. Optional Tri-Agent Automation Bridges (`D-12`)
Read-only audit and orchestration bridges live under `scripts/`:
- `scripts/codex_bridge.ps1` — OpenAI Codex CLI (`gpt-6.3-astra`)
- `scripts/kiro_bridge.ps1` — Kiro Pro CLI (`claude-sonnet-5.5` / `claude-opus-5.5`)
