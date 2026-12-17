# Hack4Biz 2026 Round 2 — Topic 1: AI Working Capital Financing Agent (Team VINfinity)

> **Submitted Commit Hash:** *(To be frozen in Phase 4 before Video Demo recording)*

## 1. Project Overview
An end-to-end **AI Working Capital Financing Agent** for Vietnamese SMEs and Household Businesses (`Hộ kinh doanh`), built on a **Hybrid Neuro-Symbolic 4-Layer Architecture**:
1. **Deterministic Financial & Policy Engine (`src/core/`):** Exact 26-week & 13-week cashflow trajectory $B(k)$, factual cash deficit vs. safety buffer separation, 10 binding Appendix A eligibility rules, VPBank alternative comparison (Section 6.3), Circular 39/2016/TT-NHNN checklist split, PII masking, and non-approval guardrails (Section 6.4).
2. **ML & Optimization Scenarios (`src/ml/`):** Behavioral liquidity pain-point detection (LightGBM on bank statement/AR/AP features), Alternative Cashflow Health Score for Household Businesses without financial statements, Monte Carlo repayment-source stress testing, and multi-product blended financing optimization.
3. **Grounded AI Agent (`src/agent/`):** Tool-calling advisor generating dual-view explanations (SME Owner + VPBank RM Pre-Appraisal Brief) with `trace_id` provenance for every figure, plus interactive What-If simulation.
4. **Web MVP (`backend/` + `frontend/`):** FastAPI REST API + React/Vite/Tailwind UI featuring an explicit CIC/data consent gate and visible RM human-in-the-loop approval before releasing any recommendation.

## 2. Quick Setup (Reproducible via `uv`)

### Prerequisites
- Python `3.12+` and [`uv`](https://docs.astral.sh/uv/)
- Node.js `20+` (for Phase 3 `frontend/`)
- Place the official BTC dataset folder at:
  `H4B S1_Round 2_Topic 1_dataset/ai-working-capital-financing/`

### Install & Verify Core Engine
```powershell
uv sync
copy .env.example .env
.venv\Scripts\python.exe scripts\verify_practice_set.py
.venv\Scripts\python.exe scripts\inspect_demo_cases.py
```

## 3. Assumptions & Limitations
- Synthetic dataset anchored at evaluation date `2026-12-03`; fixed USD/VND rate `25,400` (USD balances excluded from VND forecast).
- Only `P-VPB-OD-HDDT` (`1.7%/month`, cap `500M VND`, ~2 days disbursement) uses publicly sourced VPBank rates; other product rates are illustrative unless noted in `docs/vpbank-public-snapshot.md`.
- Simulated external services (CIC, core banking, e-invoice); the MVP **never** approves, signs, or disburses loans.

## 4. Testing & Demonstration Situations (Section 7)
*(Detailed inputs, outputs, rationale, and edge cases to be finalized in Phase 4 after E2E integration)*

| Situation | Profile | Scope | Focus |
| :--- | :---: | :---: | :--- |
| 1. Shortage with several alternatives | `SME0009` | Market | Inventory build-up ahead of orders; compare >= 2 options + VPBank alternative |
| 2. VPBank-scope advisory | `SME1091` | VPBank | Large confirmed receivables (`5.519B VND`), CIC 2, no hard collateral |
| 3. Borrowing not appropriate | `SME0007` | Market | Structural operating loss (gross margin `15.24%` < OpEx `25.14%`) |
| 4. Team-selected HKD | `SME1338` | VPBank only | Household Business (`Hộ kinh doanh`), invoice due `2026-12-05`, `P-VPB-OD-HDDT` |

> **Round 2 Security & Simulated Business Clock Disclosure:**
> For Round 2 hackathon local/API-contract execution, `role`, `X-Actor-SME-ID`, `maker_id`, `checker_id`, and `review_date` act as **simulated UI actor claims** anchored to the dataset assessment date (`2026-12-03`). Production deployment requires binding `role`, `subject`, and tenant scope to server-verified JWT/SSO claims and using an authoritative server business clock.

## 5. Kiro CLI Automation Bridge (Optional Dev Tool)
```powershell
powershell -ExecutionPolicy Bypass -File scripts\kiro_bridge.ps1 -Status
powershell -ExecutionPolicy Bypass -File scripts\kiro_bridge.ps1 -Prompt "Review src/core/" -TrustTools "read,grep"
```
