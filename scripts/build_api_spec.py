"""Build Deliverable #7: Formal API Specification (OpenAPI JSON, YAML, and Unified Theme Kit PDF).

Auto-generates enriched OpenAPI 3.1.0 artifacts and a formal Executive Banking
API specification PDF directly from `backend.main.app.openapi()` so docs stay
100% synced with the live FastAPI codebase, BRD, and Business Flow.
"""

from __future__ import annotations

import copy
import html
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.main import app, health
from scripts._doc_theme import (
    build_shared_css,
    render_back_cover,
    render_front_cover,
    render_toc_page,
)
from src.agent.legal_rag import load_legal_corpus_meta
from src.agent.llm_gateway import LLMGatewayConfig
from src.agent.orchestrator import PROMPT_TEMPLATE_SHA256, PROMPT_VERSION

OUT_DIR = ROOT / "deliverables" / "07_API_Specification"
OUT_JSON = OUT_DIR / "VINfinity_API_Specification.openapi.json"
OUT_YAML = OUT_DIR / "VINfinity_API_Specification.openapi.yaml"
OUT_PDF = OUT_DIR / "VINfinity_API Specification.pdf"
TMP_HTML = ROOT / "logs" / "api_spec.html"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

OPENAPI_SERVERS: list[dict[str, str]] = [
    {
        "url": "http://127.0.0.1:8000",
        "description": "Local Development / Sandbox FastAPI Server",
    },
    {
        "url": "https://cashcompass-api.onrender.com",
        "description": "Cloud Demo Server (Render Free Tier — ~30–50s cold start)",
    },
]

OPENAPI_TAGS: list[dict[str, str]] = [
    {
        "name": "System",
        "description": "Service health verification, runtime contract mode, SQLite availability, and canonical 4 demo cases.",
    },
    {
        "name": "Cases",
        "description": "Portfolio triage of SME/HKD profiles with default legal-name masking and urgency-first sorting.",
    },
    {
        "name": "Analysis",
        "description": "Full 3-layer analysis (26-week deterministic cashflow, capital gap, cold-start ML signals, product recommendation, and governance state).",
    },
    {
        "name": "Simulation",
        "description": "Deterministic What-If stress simulation by AR/AP invoice or macro shocks, tagged with a SHA-256 scenario fingerprint.",
    },
    {
        "name": "AI Advisory",
        "description": "PII-first RM call-note extraction, role/language-gated AI advisory chat, and contextual Guide Copilot.",
    },
    {
        "name": "Governance",
        "description": "Decoupled C1/C2 consent, Maker submission, independent 4-eyes Checker decision, SLA/fingerprint locking, and SHA-256 audit hash chain.",
    },
    {
        "name": "Reports",
        "description": "Printable advisory report payload with effective-dated legal citations unlocked only after human approval.",
    },
]

ERROR_DETAIL_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["detail"],
    "properties": {
        "detail": {
            "type": "string",
            "description": "Detailed explanation of the business-rule, governance, or security rejection reason.",
        }
    },
}

ERROR_DESCRIPTIONS: dict[str, str] = {
    "403": "Access denied (IDOR / mismatched X-Actor-SME-ID, Maker = Checker self-approval violation, or pre-approval SME access attempt).",
    "404": "Requested sme_id profile or scenario_id was not found.",
    "409": "State or safety-lock conflict (Idempotency-Key payload mismatch, missing C1 consent, unverified R-19b gate, invalid status transition, backdated review_date, missing AC-08-01b rationale, stale fingerprint/generation, or AC-08-03 hard SLA breach).",
    "422": "Pydantic schema validation error or business-rule violation (blank/invisible actor_id, invalid invoice/bill selector_error, credit-approval language, or unverified numbers failing verify_numbers).",
    "429": "Per-IP sliding-window rate limit exceeded (RATE_LIMIT_PER_MIN, default 120 requests/minute).",
}

# Exact error status matrix matching backend/main.py
ENDPOINT_ERROR_CODES: dict[tuple[str, str], list[str]] = {
    ("GET", "/api/v1/health"): ["429"],
    ("GET", "/api/v1/cases"): ["422", "429"],
    ("GET", "/api/v1/cases/{sme_id}/analyze"): ["403", "404", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/consent"): ["403", "404", "409", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/what-if"): ["403", "404", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/call-note"): ["403", "404", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/chat"): ["403", "404", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/review/submit"): ["404", "409", "422", "429"],
    ("POST", "/api/v1/cases/{sme_id}/review/decide"): ["403", "404", "409", "422", "429"],
    ("GET", "/api/v1/cases/{sme_id}/audit"): ["403", "404", "422", "429"],
    ("GET", "/api/v1/cases/{sme_id}/report"): ["403", "404", "422", "429"],
    ("POST", "/api/v1/assistant/guide"): ["422", "429"],
}

# Ordered catalog matching Section 5.1 -> 5.12
ENDPOINT_SPECS: list[dict[str, Any]] = [
    {
        "method": "GET",
        "path": "/api/v1/health",
        "title": "Service Health Check",
        "mapping": "NFR Observability · Cloud cold-start readiness (Render Free Tier)",
        "purpose": "Confirms that FastAPI is live and returns the application version, runtime contract mode (hybrid_live), SQLite availability (auto-falling back to bundled fixtures when absent), and the 4 canonical demo case IDs.",
        "rules": [
            "Requires no authentication or consent; response includes X-Request-ID and X-Process-Time-Ms observability headers.",
            "If working_capital.sqlite is absent, sqlite_available returns false while the API continues serving all 4 demo cases from src/core/fallback_fixtures.py.",
        ],
        "response_notes": "Returns HealthResponse (status='ok', version, contract_mode, sqlite_available, demo_cases).",
        "errors": [("429", "Exceeds RATE_LIMIT_PER_MIN threshold (default 120 requests/min/IP).")],
        "req_example": None,
        "req_label": "GET /api/v1/health (no request body)",
        "res_example": {
            "status": "ok",
            "version": "0.3.0-agent-ml-live",
            "contract_mode": "hybrid_live",
            "sqlite_available": True,
            "demo_cases": ["SME0009", "SME1091", "SME0007", "SME1338"],
        },
    },
    {
        "method": "GET",
        "path": "/api/v1/cases",
        "title": "SME / HKD Portfolio Triage List",
        "mapping": "UC-01 · BR-01 · PDPL 91/2025 (mask_names defaults to true)",
        "purpose": "Retrieves the portfolio list with 26-week financing need, days until need date, review status, and advice_visible flag. Positive-need cases are sorted urgency-first (SME1338 2d → SME0007 7d → SME1091 16d → SME0009 22d).",
        "rules": [
            "When role=sme, effective_mask_names=true is enforced (masking legal company names) and recommendation_type is hidden whenever advice_visible=false.",
            "If the client supplies X-Actor-SME-ID, results are automatically filtered to that single matching sme_id to prevent cross-tenant leakage.",
        ],
        "response_notes": "Returns CaseListResponse containing total count and cases (CaseListItem[]). Runtime Vietnamese taxonomy values (e.g., loai_hinh, nganh) match the synthetic dataset schema.",
        "errors": [
            ("422", "Invalid query parameter type or enum value (e.g., invalid RoleEnum)."),
            ("429", "Per-IP rate limit exceeded."),
        ],
        "req_example": None,
        "req_label": "GET /api/v1/cases?only_demo=true&mask_names=true&role=rm",
        "res_example": {
            "total": 4,
            "cases": [
                {
                    "sme_id": "SME1338",
                    "display_name": "SME1338 · Dịch vụ B2B",
                    "loai_hinh": "Hộ kinh doanh",
                    "nganh": "Dịch vụ B2B",
                    "pham_vi_tu_van": "chi_vpbank",
                    "is_demo_case": True,
                    "need_with_buffer_26w_vnd": 368000000,
                    "days_until_need_date": 2,
                    "recommendation_type": "FINANCE",
                    "review_status": "DRAFT",
                    "advice_visible": False,
                },
                {
                    "sme_id": "SME0007",
                    "display_name": "SME0007 · Logistics và vận tải",
                    "loai_hinh": "TNHH MTV",
                    "nganh": "Logistics và vận tải",
                    "pham_vi_tu_van": "thi_truong",
                    "is_demo_case": True,
                    "need_with_buffer_26w_vnd": 3349000000,
                    "days_until_need_date": 7,
                    "recommendation_type": "DO_NOT_BORROW_STRUCTURAL",
                    "review_status": "DRAFT",
                    "advice_visible": False,
                },
            ],
        },
    },
    {
        "method": "GET",
        "path": "/api/v1/cases/{sme_id}/analyze",
        "title": "Full 3-Layer Case Analysis (Deterministic + ML + Governance)",
        "mapping": "Case §6.2 (Analyze/Forecast/Evaluate/Recommend) · §6.3 (VPBank Alt) · Role Firewall",
        "purpose": "Primary analysis endpoint returning the 26-week cashflow trajectory (B(k), seasonal overlay, CFaR P50/P90/P95 bands), capital gap metrics (factual deficit separated from safety buffer), Cold-Start ML signals, DecisionPackage, missing-data SoR notices, and GovernanceState.",
        "rules": [
            "Pre-Approval Firewall (role=sme & advice_visible=false): sets decision=null, strips internal credit fields (nhom_no_cic, no_qua_han, han_muc_chua_dung_vnd, loai_tsbd, gia_tri_tsbd_vnd, missing_docs_count), and marks trace.pre_approval_locked=true.",
            "Internal RAROC Pricing Firewall (role=sme post-approval): mask_sme_decision() sets break_even_rate_pct=null and strips break-even rate notes.",
            "Supports optional scenario_id for a pinned What-If scenario; if the scenario differs from the approved snapshot, the ghost-approval guard sets fingerprint_matches=false and hides SME advice.",
        ],
        "response_notes": "Returns AnalyzeResponse across all 3 architectural layers (case_summary, cashflow_26w, gap_metrics, ml_signals, decision?, missing_data_notices, trace, governance).",
        "errors": [
            ("403", "Header X-Actor-SME-ID does not match sme_id or is blank/whitespace (logs IDOR_CROSS_TENANT_BLOCKED)."),
            ("404", "Requested sme_id or scenario_id does not exist."),
            ("422", "Invalid role query parameter."),
            ("429", "Per-IP rate limit exceeded."),
        ],
        "req_example": None,
        "req_label": "GET /api/v1/cases/SME0009/analyze?role=rm",
        "res_example": {
            "sme_id": "SME0009",
            "role": "rm",
            "gap_metrics": {
                "safety_buffer_vnd": 345848000,
                "min_26w_bal_vnd": -4959512000,
                "min_26w_week": 4,
                "factual_deficit_26w_vnd": 4959512000,
                "need_with_buffer_26w_vnd": 5306000000,
                "recovery_week": 21,
                "need_date": "2026-12-25",
                "days_until_need_date": 22,
            },
            "ml_signals": {
                "model_status": "cold_start_baseline",
                "lifecycle_mode": "cold_start",
                "alt_credit_risk": {
                    "cashflow_health_score": 66.1,
                    "risk_tier": "MEDIUM",
                    "uses_cic_or_bctc": False,
                },
            },
            "decision": {
                "recommendation_type": "FINANCE",
                "primary_product": {
                    "product_id": "P-MB-WC",
                    "recommended_limit_vnd": 5306000000,
                    "interest_rate_pct": 10.36,
                    "disbursement_days": 10,
                },
                "vpbank_alternative": {
                    "product_id": "P-VPB-REV",
                    "break_even_rate_pct": 9.77,
                    "disbursement_days": 8,
                },
                "blended_plan": {"estimated_interest_cost_vnd": 229195941},
            },
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/consent",
        "title": "Grant or Withdraw Decoupled Consent (C1 / C2 / Customer Data)",
        "mapping": "Case §6.4 · PDPL 91/2025 Art. 9–10 · UC-11 · AC-08-05",
        "purpose": "Records granular customer consent across 3 separate scopes: customer_data, cic_app_c1 (in-app preliminary screening consent required before submission), and cic_legal_c2 (formal CIC authorization reserved for Stage 6 appraisal).",
        "rules": [
            "Right-to-Withdraw: setting granted=false on customer_data or cic_app_c1 immediately triggers Monotonic Re-Masking (advice_visible=false, review_status=CONSENT_WITHDRAWN, increments authority_generation, and clears idempotency cache).",
            "Re-granting consent NEVER restores a prior approval; the RM must submit a fresh review cycle.",
            "Supports Idempotency-Key; free-text note is PII-masked before writing to the SHA-256 audit log.",
        ],
        "response_notes": "Returns ReviewStateResponse (sme_id, updated governance state, and runtime message_vi).",
        "errors": [
            ("403", "Header X-Actor-SME-ID mismatches sme_id (IDOR)."),
            ("404", "Profile sme_id not found."),
            ("409", "Reused Idempotency-Key with a different request payload."),
            ("422", "Missing required field or invalid consent_type enum."),
            ("429", "Per-IP rate limit exceeded."),
        ],
        "req_label": "POST /api/v1/cases/SME1338/consent  (Header: Idempotency-Key: consent-key-001)",
        "req_example": {
            "consent_type": "cic_app_c1",
            "granted": True,
            "actor_id": "sme_1338",
            "note": "Consent granted for preliminary working-capital analysis.",
        },
        "res_example": {
            "sme_id": "SME1338",
            "governance": {
                "advice_visible": False,
                "review_status": "DRAFT",
                "revision": 1,
                "authority_generation": 1,
                "consent": {
                    "customer_data": True,
                    "cic_app_c1": True,
                    "cic_legal_c2": False,
                    "right_to_withdraw_active": True,
                },
            },
            "message_vi": "Đã cấp quyền 'cic_app_c1'.",
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/what-if",
        "title": "Deterministic What-If Cashflow Stress Simulation",
        "mapping": "BR-14 · Scenario Pinning · 26-Week Cashflow Stress Test",
        "purpose": "Recomputes the full 26-week cashflow, financing need, and product decision under stress variables: AR collection delay (ar_delay_weeks or targeted invoice_id), revenue shock (revenue_shock_pct), supplier extension (supplier_extension_days or targeted bill_id), and owner equity injection (owner_equity_vnd).",
        "rules": [
            "Generates a deterministic scenario ID SCN-{sme_id}-{hash8} and scenario_fingerprint_sha256 so the RM can pin the scenario into /review/submit.",
            "Flags inflows or liabilities pushed past Week 26 via beyond_w26_inflows_vnd and beyond_w26_liabilities.",
            "Blocked with HTTP 403 for pre-approval SMEs until advice_visible=true; note is PII-masked prior to SHA-256 hashing.",
        ],
        "response_notes": "Returns WhatIfResponse comparing base_need_vnd ↔ adjusted_need_vnd and base_recommendation ↔ adjusted_recommendation.",
        "errors": [
            ("403", "IDOR (X-Actor-SME-ID mismatch) or role=sme calling while advice_visible=false."),
            ("404", "Profile sme_id not found."),
            ("422", "Pydantic range violation (e.g., ar_delay_weeks > 12) or invalid invoice_id/bill_id (selector_error)."),
            ("429", "Per-IP rate limit exceeded."),
        ],
        "req_label": "POST /api/v1/cases/SME1091/what-if?role=rm",
        "req_example": {
            "ar_delay_weeks": 2,
            "revenue_shock_pct": 0.0,
            "supplier_extension_days": 0,
            "owner_equity_vnd": 0,
            "note": "Supermarket buyer confirmed 2-week payment delay",
        },
        "res_example": {
            "sme_id": "SME1091",
            "scenario_id": "SCN-SME1091-f1f50859",
            "base_need_vnd": 4035000000,
            "adjusted_need_vnd": 8001000000,
            "adjusted_need_date": "2026-12-03",
            "base_recommendation": "FINANCE",
            "adjusted_recommendation": "PARTIAL_PLUS_OWNER",
            "summary_vi": "Kịch bản SCN-SME1091-f1f50859: Nhu cầu vốn điều chỉnh từ 4,035,000,000 VND thành 8,001,000,000 VND (PARTIAL_PLUS_OWNER).",
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/call-note",
        "title": "PII-First RM Call-Note Extraction to What-If Scenario",
        "mapping": "BR-15 / BR-16 · PII-First Masking · Hybrid Regex + LLM JSON",
        "purpose": "Masks PII from raw RM call notes first, extracts structured cashflow shock parameters (AR delay, AP extension, revenue shock, owner equity, AR-/AP- IDs), and automatically executes /what-if to return a ready-to-pin scenario in one step.",
        "rules": [
            "Always runs mask_pii_first() before extraction or external LLM calls; aggregate phrases ('toàn bộ' / 'all receipts') clear stale invoice_id selectors.",
            "Prioritizes deterministic bilingual VN/EN regex extraction (e.g., '1.5 tỷ' → 1,500,000,000; ignores non-revenue percentages like interest rate drops) and invokes LLM JSON schema only when regex finds zero parameters.",
            "All extracted parameters are clamped to the same safe bounds as WhatIfRequest.",
        ],
        "response_notes": "Returns CallNoteParseResponse containing pii_masked_note, extracted_adjustments, suggested_scenario_id, and warnings.",
        "errors": [
            ("403", "IDOR (X-Actor-SME-ID mismatch) or role=sme calling while advice_visible=false."),
            ("404", "Profile sme_id not found."),
            ("422", "Blank raw_note or blank actor_id."),
            ("429", "Per-IP rate limit exceeded."),
        ],
        "req_label": "POST /api/v1/cases/SME1091/call-note?role=rm",
        "req_example": {
            "raw_note": "Anh Minh SĐT 0912345678 MST 0101234567 báo trễ 2 tuần, góp vốn 1.5 tỷ",
            "actor_id": "rm_01",
        },
        "res_example": {
            "sme_id": "SME1091",
            "pii_masked_note": "Anh Minh SĐT [MASKED_PHONE] MST [MASKED_PHONE] báo trễ 2 tuần, góp vốn 1.5 tỷ",
            "extracted_adjustments": {
                "ar_delay_weeks": 2,
                "revenue_shock_pct": 0.0,
                "supplier_extension_days": 0,
                "owner_equity_vnd": 1500000000,
                "invoice_id": None,
                "bill_id": None,
            },
            "suggested_scenario_id": "SCN-SME1091-3a3e1e01",
            "warnings": ["Đã tự động che 2 trường PII trước khi trích xuất."],
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/chat",
        "title": "Guardrailed AI Advisory Chat (Dual-Persona & 8 Read-Only Tools)",
        "mapping": "Deliverable #08 · VPBank Red Lines #1–#4 · Bilingual VI/EN",
        "purpose": "Orchestrates contextual Q&A for SME/HKD owners or RM/Credit Reviewers via AgentOrchestrator (Financial Advisory + fail-closed Legal & Compliance Critic), returning effective-dated legal citations, tool audit trace, and GuardrailReport.",
        "rules": [
            "Mandatory security pipeline order: (1) IDOR check → (2) mask_pii_first on message & history → (3) scan_multi_turn_injection → (4) scan_cross_sme_leakage (Red Line #4) → (5) detect_missing_data_or_rate_guarantee_query (logs AI_QUERY_UNANSWERED_LOGGED) → (6) Orchestrator + Critic.",
            "Supports lang='vi' or 'en' (English localization passes a 6-gate post-check including verify_numbers & RAROC/internal code filtering). Supports stateless sme_self_service_consent=true without mutating governance state.",
        ],
        "response_notes": "Returns ChatResponse (sme_id, reply, citations, guardrails, used_tools). Blocked turns still return HTTP 200 with guardrail flags populated and are logged to the SHA-256 audit chain.",
        "errors": [
            ("403", "Header X-Actor-SME-ID mismatches sme_id (IDOR)."),
            ("404", "Profile sme_id or scenario_id not found."),
            ("422", "Empty message / > 4,000 chars, history > 20 turns, or invalid enum."),
            ("429", "Per-IP rate limit exceeded."),
        ],
        "req_label": "POST /api/v1/cases/SME1091/chat",
        "req_example": {
            "role": "rm",
            "persona": "credit_reviewer",
            "message": "Summarize the 26-week cashflow deficit and top option.",
            "lang": "en",
            "history": [],
        },
        "res_example": {
            "sme_id": "SME1091",
            "reply": "[credit_reviewer] SME1091: Financing need including buffer is 4,035,000,000 VND (factual deficit 3,157,704,000 VND, buffer 877,044,000 VND, trough at Week 4). Engine outcome: FINANCE — P-VPB-FACT (4,035,000,000 VND)...",
            "citations": [
                {
                    "doc_id": "LAW-32-2024-ART102-1",
                    "article": "Điều 102(1)",
                    "effective_date": "2024-07-01",
                }
            ],
            "guardrails": {
                "pii_masked": True,
                "pii_redactions": 0,
                "injection_blocked": False,
                "multi_turn_scanned": True,
                "numbers_verified": True,
                "critic_remediated": False,
                "provider_used": "deterministic_fallback",
            },
            "used_tools": [
                "get_cashflow_summary",
                "get_product_recommendation",
                "query_legal_rag",
            ],
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/review/submit",
        "title": "RM (Maker) Submit Advisory Package for 4-Eyes Review",
        "mapping": "UC-08 · Law 32/2024/QH15 Art. 102(4) · AC-08-04a · R-19b Gate",
        "purpose": "Freezes the input data + pinned What-If scenario snapshot (frozen_fingerprint_sha256), validates narrative language and numbers against the Engine, transitions status to PENDING_REVIEW, and records the Maker in prior_maker_ids to prevent self-approval.",
        "rules": [
            "Requires both customer_data=true and cic_app_c1=true consents (missing → HTTP 409).",
            "Profiles flagged with r19b_flag=true require r19b_a01_verified=true (repayment source & debt-service check).",
            "Superseded Re-Masking: submitting a new cycle immediately sets advice_visible=false, increments revision & authority_generation, and clears prior idempotency cache.",
        ],
        "response_notes": "Returns ReviewStateResponse in PENDING_REVIEW status with frozen_fingerprint_sha256.",
        "errors": [
            ("404", "Profile sme_id or scenario_id to freeze was not found."),
            ("409", "Idempotency-Key payload conflict; missing customer_data/C1 consent; or R-19b profile missing r19b_a01_verified=true."),
            ("422", "Blank/invisible maker_id; credit-approval language in narrative; or unverified numbers failing verify_numbers (AC-08-04a)."),
            ("429", "Per-IP rate limit exceeded."),
        ],
        "req_label": "POST /api/v1/cases/SME1338/review/submit  (Header: Idempotency-Key: submit-001)",
        "req_example": {
            "maker_id": "rm_an_01",
            "narrative": "Recommend reviewing P-VPB-OD-HDDT for 368 million VND.",
            "prompt_hash": "cashcompass-prompt-v1.0",
            "rm_notes": "Verified e-invoice output records.",
            "r19b_a01_verified": False,
        },
        "res_example": {
            "sme_id": "SME1338",
            "governance": {
                "advice_visible": False,
                "review_status": "PENDING_REVIEW",
                "revision": 1,
                "authority_generation": 1,
                "frozen_fingerprint_sha256": "4dcc1cb492cde4525ff28f0a7b11a7fe6ede76db8ee9b2b5c1cd077a16c38b7f",
                "maker_id": "rm_an_01",
            },
            "message_vi": "Đã trình duyệt vòng 1 (advice_visible=False tới khi Checker duyệt).",
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/cases/{sme_id}/review/decide",
        "title": "Independent Credit Checker 4-Eyes Decision (Approve / Reject / Request Changes)",
        "mapping": "UC-08 · AC-08-01b · AC-08-03 (Hard SLA Lock) · Pre-Decision Lock",
        "purpose": "Executes the advisory release decision by an independent Checker (Maker ≠ Checker). This authorizes releasing advisory output to the SME — it is NEVER a credit approval or disbursement commitment.",
        "rules": [
            "Enforces Maker ≠ Checker across all prior_maker_ids normalized via NFKC/zero-width/casefold (violation → HTTP 403).",
            "REJECT and REQUEST_CHANGES require a non-empty comment after stripping invisible characters (AC-08-01b → HTTP 409), immediately clearing idempotency cache and keeping advice_visible=false.",
            "Pre-Decision Lock on APPROVE (HTTP 409): active C1/customer_data consent, matching expected_authority_generation & frozen_fingerprint_sha256, non-backdated review_date >= reference_date, hard SLA AC-08-03 (review_date + disbursement_days <= need_date, no override bypass), and R-19b verification if flagged.",
        ],
        "response_notes": "Returns ReviewStateResponse with updated review_status, advice_visible, and writes REVIEW_{ACTION} to the SHA-256 audit log (with PII-masked comment).",
        "errors": [
            ("403", "4-eyes violation: checker_id matches current maker_id or any prior_maker_ids."),
            ("404", "Profile sme_id not found."),
            ("409", "Idempotency-Key conflict; status ≠ PENDING_REVIEW; backdated review_date; missing AC-08-01b comment; withdrawn consent; stale fingerprint/generation; AC-08-03 SLA breach; or missing r19b_a01_verified."),
            ("422", "Blank/invisible checker_id or invalid schema."),
            ("429", "Per-IP rate limit exceeded."),
        ],
        "req_label": "POST /api/v1/cases/SME1338/review/decide  (Header: Idempotency-Key: decide-001)",
        "req_example": {
            "checker_id": "checker_binh_02",
            "action": "APPROVE",
            "review_date": "2026-12-03",
            "expected_fingerprint_sha256": "4dcc1cb492cde4525ff28f0a7b11a7fe6ede76db8ee9b2b5c1cd077a16c38b7f",
            "comment": "Eligible for advisory release within 2-day SLA.",
        },
        "res_example": {
            "sme_id": "SME1338",
            "governance": {
                "advice_visible": True,
                "review_status": "APPROVED",
                "sla_deadline_ok": True,
                "disbursement_days": 2,
                "days_until_need_date": 2,
                "maker_id": "rm_an_01",
                "checker_id": "checker_binh_02",
            },
            "message_vi": "Đã phê duyệt hồ sơ (advice_visible=True).",
        },
    },
    {
        "method": "GET",
        "path": "/api/v1/cases/{sme_id}/audit",
        "title": "Tamper-Evident Audit Trail (SHA-256 Hash Chain)",
        "mapping": "Case §6.4 · NFR Observability & Audit · Tamper-Evidence",
        "purpose": "Returns the sequential (seq) governance, simulation, AI chat, and security-block event log for a case, together with a live-recomputed chain_valid boolean to detect any tampering.",
        "rules": [
            "Genesis entry uses prev_hash = '0' × 64; every subsequent entry computes entry_hash = SHA256(canonical_json({seq, timestamp, actor_id, action, sme_id, payload_summary, prev_hash})).",
            "All free-text inputs (note, comment, rm_notes, message) pass through mask_pii_first() prior to hashing.",
        ],
        "response_notes": "Returns AuditLogResponse (sme_id, chain_valid, entries[]).",
        "errors": [
            ("403", "Header X-Actor-SME-ID mismatches sme_id (IDOR)."),
            ("404", "Profile sme_id not found."),
            ("422", "Invalid role parameter."),
            ("429", "Per-IP rate limit exceeded."),
        ],
        "req_example": None,
        "req_label": "GET /api/v1/cases/SME1338/audit?role=rm",
        "res_example": {
            "sme_id": "SME1338",
            "chain_valid": True,
            "entries": [
                {
                    "seq": 4,
                    "timestamp": "2026-12-23T14:03:09.444095+00:00",
                    "actor_id": "checker_binh_02",
                    "action": "REVIEW_APPROVE",
                    "sme_id": "SME1338",
                    "payload_summary": {
                        "revision": 1,
                        "advice_visible": True,
                        "review_date": "2026-12-03",
                        "frozen_fingerprint_sha256": "4dcc1cb492cde4525ff28f0a7b11a7fe6ede76db8ee9b2b5c1cd077a16c38b7f",
                    },
                    "prev_hash": "3d76d647257ed619e381a1b0b54a68f41c6c65abfaec0340cd0ac42ce74aecee",
                    "entry_hash": "3bcb8794d72c46240acd423099e0437f40971e523265e09185724188704bf9d3",
                }
            ],
        },
    },
    {
        "method": "GET",
        "path": "/api/v1/cases/{sme_id}/report",
        "title": "Printable Frozen Advisory Report Payload",
        "mapping": "Case §6.4 · Deliverable #05 · Circular 39/2016 + 29/2026 + Law 91/2025",
        "purpose": "Delivers the frozen advisory report payload tied to pinned_scenario_id, stamped with input_fingerprint_sha256 and up to 4 effective-dated legal citations.",
        "rules": [
            "For role=sme, requires advice_visible=true (unapproved or consent-withdrawn cases are strictly blocked with HTTP 403).",
            "For role=sme, continues enforcing mask_sme_decision() to hide internal VPBank RAROC break-even rate (e.g., 9.77% on SME0009).",
        ],
        "response_notes": "Returns ReportResponse with case_summary, gap_metrics, decision, ml_signals, and citations (up to 4 legal provisions).",
        "errors": [
            ("403", "IDOR (X-Actor-SME-ID mismatch) or role=sme calling while advice_visible=false."),
            ("404", "Profile sme_id not found."),
            ("422", "Invalid role parameter."),
            ("429", "Per-IP rate limit exceeded."),
        ],
        "req_example": None,
        "req_label": "GET /api/v1/cases/SME1338/report?role=rm",
        "res_example": {
            "sme_id": "SME1338",
            "role": "rm",
            "review_status": "APPROVED",
            "pinned_scenario_id": None,
            "input_fingerprint_sha256": "4dcc1cb492cde4525ff28f0a7b11a7fe6ede76db8ee9b2b5c1cd077a16c38b7f",
            "decision": {
                "recommendation_type": "FINANCE",
                "primary_product": {
                    "product_id": "P-VPB-OD-HDDT",
                    "recommended_limit_vnd": 368000000,
                    "interest_rate_pct": 20.4,
                    "disbursement_days": 2,
                },
            },
            "citations": [
                {"doc_id": "LAW-32-2024-ART102-1"},
                {"doc_id": "CIR-29-2026-ART2"},
                {"doc_id": "DEC-254-2026-EINV"},
                {"doc_id": "LAW-91-2025-ART9-10"},
            ],
        },
    },
    {
        "method": "POST",
        "path": "/api/v1/assistant/guide",
        "title": "Contextual Navigation Copilot & CSKH Escalation",
        "mapping": "UX Onboarding · RAROC Firewall · 24/7 VPBank SME Support Escalation",
        "purpose": "Answers UI workflow questions and recommends next actions based on route, active_case_id, role, and lang, returning up to 2 deep-link action buttons (suggested_actions) and escalating out-of-scope or complaint requests to VPBank SME Support.",
        "rules": [
            "Runs mask_pii_first() on message and up to 6 recent history turns before invoking LLM Gateway (Gemini primary → smart deterministic fallback).",
            "Escalation keywords ('skip check', 'approve loan now', 'waive cic', 'override', 'complaint', 'cskh', etc.) short-circuit to escalate_cskh=true with Hotline 1900 234 568.",
            "When role=sme, strips internal RAROC break-even rate (9.77%) before returning.",
        ],
        "response_notes": "Returns GuideChatResponse (reply, suggested_actions[], escalate_cskh, provider_used, pii_redacted).",
        "errors": [
            ("422", "Empty message / > 1,000 chars, history > 8 turns, or invalid enum."),
            ("429", "Per-IP rate limit exceeded."),
        ],
        "req_label": "POST /api/v1/assistant/guide",
        "req_example": {
            "message": "How should I process case SME1338?",
            "route": "#/rm",
            "active_case_id": "SME1338",
            "role": "rm",
            "lang": "en",
            "history": [],
        },
        "res_example": {
            "reply": "### SME1338 · Urgent Household Business Working-Capital Gap\n- **Financing need:** **368,000,000 VND** (peak Week 1 deficit **337,999,000 VND**, due 2026-12-05).\n- **Recommended action:** Open **Simulation** to test extending invoice `AP-SME1338-0037` by **15 days** (reduces need to **352,000,000 VND**)...",
            "suggested_actions": [
                {"label": "View SME1338 Forecast", "hash": "#/forecast/SME1338"},
                {"label": "Compare SME1338 Options", "hash": "#/forecast/SME1338/compare"},
            ],
            "escalate_cskh": False,
            "provider_used": "deterministic_fallback",
            "pii_redacted": False,
        },
    },
]


def _find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("Google Chrome or Microsoft Edge was not found for PDF export.")


def _git_short_hash() -> str:
    res = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return res.stdout.strip() if res.returncode == 0 and res.stdout.strip() else "unknown"


def enrich_openapi_spec(raw_spec: dict[str, Any]) -> dict[str, Any]:
    """Return enriched English OpenAPI 3.1.0 dict without mutating FastAPI runtime."""
    spec = copy.deepcopy(raw_spec)
    spec.setdefault("info", {})["description"] = (
        "Formal REST v1 API Contract covering Layer A (Deterministic Financial Core), "
        "Layer B (Cold-Start ML, Versioned Legal RAG & Guardrailed AI Agent), and "
        "Layer C (Consent, 4-Eyes Maker-Checker Governance & SHA-256 Audit Trail)."
    )
    spec["servers"] = OPENAPI_SERVERS
    spec["tags"] = OPENAPI_TAGS

    for path, methods in spec.get("paths", {}).items():
        for method, meta in methods.items():
            m_upper = method.upper()
            if m_upper not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
                continue
            responses = meta.setdefault("responses", {})
            for code in ENDPOINT_ERROR_CODES.get((m_upper, path), []):
                if code in responses:
                    continue
                responses[code] = {
                    "description": ERROR_DESCRIPTIONS[code],
                    "content": {
                        "application/json": {
                            "schema": ERROR_DETAIL_SCHEMA,
                        }
                    },
                }
    return spec


def _schema_label(schema: dict[str, Any] | None) -> str:
    if not schema:
        return "—"
    if "$ref" in schema:
        return str(schema["$ref"]).rsplit("/", 1)[-1]
    t = schema.get("type")
    if t == "array":
        return f"array<{_schema_label(schema.get('items'))}>"
    if "anyOf" in schema:
        parts = [_schema_label(s) for s in schema["anyOf"] if isinstance(s, dict)]
        has_null = any(isinstance(s, dict) and s.get("type") == "null" for s in schema["anyOf"])
        non_null = [p for p in parts if p != "null"]
        return " | ".join(non_null) + ("?" if has_null else "")
    if "const" in schema:
        return repr(schema["const"])
    if "enum" in schema:
        vals = [str(v) for v in schema["enum"]]
        preview = ", ".join(vals[:4]) + (", …" if len(vals) > 4 else "")
        return f"enum({preview})"
    return str(t or "object")


def _extract_constraints(schema: dict[str, Any] | None) -> str:
    if not schema:
        return "—"
    target = schema
    if "anyOf" in schema:
        non_null = [
            s for s in schema["anyOf"] if isinstance(s, dict) and s.get("type") != "null"
        ]
        if non_null:
            target = non_null[0]
    parts: list[str] = []
    if "minimum" in target:
        parts.append(f"min={target['minimum']}")
    if "maximum" in target:
        parts.append(f"max={target['maximum']}")
    if "minLength" in target:
        parts.append(f"minLen={target['minLength']}")
    if "maxLength" in target:
        parts.append(f"maxLen={target['maxLength']}")
    if "maxItems" in target:
        parts.append(f"maxItems={target['maxItems']}")
    if "format" in target:
        parts.append(f"fmt={target['format']}")
    if "enum" in target and len(target["enum"]) <= 4:
        parts.append("{" + ", ".join(str(v) for v in target["enum"]) + "}")
    if "const" in target:
        parts.append(f"={target['const']!r}")
    return ", ".join(parts) if parts else "—"


def _format_default(schema: dict[str, Any]) -> str:
    if "default" not in schema:
        return "—"
    val = schema["default"]
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (list, dict)):
        return json.dumps(val, ensure_ascii=False)
    s = str(val)
    if s == "":
        return '""'
    return s[:38] + "…" if len(s) > 41 else s


def _resolve_ref(spec: dict[str, Any], schema: dict[str, Any] | None) -> dict[str, Any]:
    if not schema or "$ref" not in schema:
        return schema or {}
    name = str(schema["$ref"]).rsplit("/", 1)[-1]
    return spec.get("components", {}).get("schemas", {}).get(name, {})


def _render_master_endpoint_table(spec: dict[str, Any]) -> tuple[str, int]:
    rows: list[str] = []
    count = 0
    for ep in ENDPOINT_SPECS:
        method = ep["method"]
        path = ep["path"]
        meta = spec.get("paths", {}).get(path, {}).get(method.lower(), {})
        if not meta:
            raise ValueError(f"Endpoint {method} {path} missing from OpenAPI spec!")
        count += 1
        tag = ", ".join(meta.get("tags", [])) or "—"
        req_s = meta.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
        req_label = _schema_label(req_s) if req_s else "—"
        res_s = meta.get("responses", {}).get("200", {}).get("content", {}).get("application/json", {}).get("schema")
        res_label = _schema_label(res_s) if res_s else "—"
        err_badges = " ".join(
            f"<span class='err-pill e-{html.escape(c)}'>{html.escape(c)}</span>"
            for c in ENDPOINT_ERROR_CODES.get((method, path), [])
        )
        rows.append(
            "<tr>"
            f"<td class='mono center'>5.{count}</td>"
            f"<td class='center'><span class='method m-{method.lower()}'>{method}</span></td>"
            f"<td class='nowrap-code'><code>{html.escape(path)}</code></td>"
            f"<td>{html.escape(tag)}</td>"
            f"<td>{html.escape(ep['title'])}</td>"
            f"<td class='nowrap-code'><code>{html.escape(req_label)}</code></td>"
            f"<td class='nowrap-code'><code>{html.escape(res_label)}</code></td>"
            f"<td>{err_badges or '—'}</td>"
            "</tr>"
        )
    live_total = sum(
        1
        for methods in spec.get("paths", {}).values()
        for m in methods
        if m.upper() in ("GET", "POST", "PUT", "PATCH", "DELETE")
    )
    if count != live_total:
        raise ValueError(f"Master table count ({count}) != live OpenAPI routes ({live_total})")
    return "\n".join(rows), count


def _render_endpoint_input_table(spec: dict[str, Any], method: str, path: str) -> str:
    meta = spec.get("paths", {}).get(path, {}).get(method.lower(), {})
    rows: list[str] = []
    for p in meta.get("parameters", []):
        p_schema = p.get("schema", {})
        loc = str(p.get("in", "")).upper()
        req = "Yes" if p.get("required") else "No"
        rows.append(
            "<tr>"
            f"<td><span class='loc-pill loc-{loc.lower()}'>{html.escape(loc)}</span></td>"
            f"<td><code>{html.escape(str(p.get('name', '')))}</code></td>"
            f"<td><code>{html.escape(_schema_label(p_schema))}</code></td>"
            f"<td class='center'>{req}</td>"
            f"<td><small>{html.escape(_extract_constraints(p_schema))}</small></td>"
            f"<td><small><code>{html.escape(_format_default(p_schema))}</code></small></td>"
            "</tr>"
        )

    req_schema = meta.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
    if req_schema:
        resolved = _resolve_ref(spec, req_schema)
        body_req = set(resolved.get("required", []))
        for field_name, field_schema in resolved.get("properties", {}).items():
            req = "Yes" if field_name in body_req else "No"
            rows.append(
                "<tr>"
                "<td><span class='loc-pill loc-body'>BODY</span></td>"
                f"<td><code>{html.escape(field_name)}</code></td>"
                f"<td><code>{html.escape(_schema_label(field_schema))}</code></td>"
                f"<td class='center'>{req}</td>"
                f"<td><small>{html.escape(_extract_constraints(field_schema))}</small></td>"
                f"<td><small><code>{html.escape(_format_default(field_schema))}</code></small></td>"
                "</tr>"
            )

    if not rows:
        return "<p class='muted-note'><em>No input parameters (path / query / header / body).</em></p>"
    return (
        "<table class='spec-tbl'>"
        "<thead><tr>"
        "<th style='width:9%;'>In</th>"
        "<th style='width:24%;'>Field</th>"
        "<th style='width:22%;'>Type</th>"
        "<th style='width:9%;text-align:center;'>Req</th>"
        "<th style='width:22%;'>Validation Constraints</th>"
        "<th style='width:14%;'>Default</th>"
        "</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
    )


def _render_endpoint_details(spec: dict[str, Any]) -> str:
    sections: list[str] = []
    for idx, ep in enumerate(ENDPOINT_SPECS, start=1):
        method = ep["method"]
        path = ep["path"]
        meta = spec.get("paths", {}).get(path, {}).get(method.lower(), {})
        tag = ", ".join(meta.get("tags", [])) or "—"
        res_s = meta.get("responses", {}).get("200", {}).get("content", {}).get("application/json", {}).get("schema")
        res_label = _schema_label(res_s)

        rules_html = "".join(f"<li>{html.escape(r)}</li>" for r in ep["rules"])
        err_rows = "".join(
            f"<tr><td class='center'><span class='err-pill e-{html.escape(code)}'>{html.escape(code)}</span></td>"
            f"<td>{html.escape(reason)}</td></tr>"
            for code, reason in ep["errors"]
        )
        input_table = _render_endpoint_input_table(spec, method, path)

        if ep["req_example"] is not None:
            req_json = json.dumps(ep["req_example"], ensure_ascii=False, indent=2)
            req_block = (
                "<div class='json-col'>"
                f"<div class='json-label'>Request Example · <code>{html.escape(ep['req_label'])}</code></div>"
                f"<pre class='json-pre'>{html.escape(req_json)}</pre>"
                "</div>"
            )
            res_json = json.dumps(ep["res_example"], ensure_ascii=False, indent=2)
            res_block = (
                "<div class='json-col'>"
                f"<div class='json-label'>Response 200 Example · <code>{html.escape(res_label)}</code></div>"
                f"<pre class='json-pre'>{html.escape(res_json)}</pre>"
                "</div>"
            )
            examples_html = f"<div class='json-pair'>{req_block}{res_block}</div>"
        else:
            res_json = json.dumps(ep["res_example"], ensure_ascii=False, indent=2)
            examples_html = (
                "<div class='json-single'>"
                f"<div class='json-label'>Call: <code>{html.escape(ep['req_label'])}</code> → Response 200 · <code>{html.escape(res_label)}</code></div>"
                f"<pre class='json-pre'>{html.escape(res_json)}</pre>"
                "</div>"
            )

        sections.append(
            "<section class='ep-section'>"
            "<div class='ep-header'>"
            f"<div class='ep-head-left'><span class='ep-num'>5.{idx}</span> "
            f"<span class='method m-{method.lower()}'>{method}</span> "
            f"<code class='ep-path'>{html.escape(path)}</code></div>"
            f"<span class='ep-tag'>{html.escape(tag)}</span>"
            "</div>"
            f"<div class='ep-title'>{html.escape(ep['title'])}</div>"
            f"<div class='ep-map'><strong>Traceability:</strong> {html.escape(ep['mapping'])}</div>"
            f"<p class='ep-desc'>{html.escape(ep['purpose'])}</p>"
            f"<ul class='ep-rules'>{rules_html}</ul>"
            "<div class='sub-label'>Inputs (Path / Query / Header / Body)</div>"
            f"{input_table}"
            f"<div class='sub-label'>Success Response (<code>200 OK</code>)</div>"
            f"<p class='ep-out'><code>{html.escape(res_label)}</code> — {html.escape(ep['response_notes'])}</p>"
            "<div class='sub-label'>HTTP Error Codes &amp; Trigger Conditions</div>"
            "<table class='err-mini'><thead><tr><th style='width:11%;text-align:center;'>Code</th><th>Trigger Condition</th></tr></thead>"
            f"<tbody>{err_rows}</tbody></table>"
            f"{examples_html}"
            "</section>"
        )
    return "\n".join(sections)


def _render_component_schemas(spec: dict[str, Any]) -> str:
    schemas = spec.get("components", {}).get("schemas", {})
    enum_cards: list[str] = []
    obj_cards: list[str] = []

    for name in sorted(schemas.keys()):
        body = schemas[name]
        if "enum" in body:
            vals = " ".join(f"<code class='enum-val'>{html.escape(str(v))}</code>" for v in body["enum"])
            enum_cards.append(
                "<div class='schema-card enum-card'>"
                f"<div class='schema-head'><code>{html.escape(name)}</code> <span class='tag-pill'>ENUM</span></div>"
                f"<div class='schema-body'>{vals}</div></div>"
            )
            continue
        props = body.get("properties", {})
        required = set(body.get("required", []))
        if not props:
            continue
        prop_rows: list[str] = []
        for field_name, field_schema in props.items():
            req_mark = "Yes" if field_name in required else "No"
            prop_rows.append(
                "<tr>"
                f"<td><code>{html.escape(field_name)}</code></td>"
                f"<td><code>{html.escape(_schema_label(field_schema))}</code></td>"
                f"<td class='center'>{req_mark}</td>"
                f"<td><small>{html.escape(_extract_constraints(field_schema))}</small></td>"
                f"<td><small><code>{html.escape(_format_default(field_schema))}</code></small></td>"
                "</tr>"
            )
        obj_cards.append(
            "<div class='schema-card'>"
            f"<div class='schema-head'><code>{html.escape(name)}</code> <span class='count-pill'>{len(props)} fields</span></div>"
            "<table class='mini'><thead><tr>"
            "<th style='width:28%;'>Field</th>"
            "<th style='width:25%;'>Type</th>"
            "<th style='width:9%;text-align:center;'>Req</th>"
            "<th style='width:21%;'>Constraints</th>"
            "<th style='width:17%;'>Default</th>"
            "</tr></thead>"
            f"<tbody>{''.join(prop_rows)}</tbody></table></div>"
        )

    return (
        "<div class='enum-grid'>" + "\n".join(enum_cards) + "</div>"
        + "\n".join(obj_cards)
    )


def build_html(spec: dict[str, Any], endpoint_count: int, commit_hash: str) -> str:
    info = spec.get("info", {})
    app_ver = str(info.get("version", ""))
    health_obj = health()
    schema_count = len(spec.get("components", {}).get("schemas", {}))
    corpus_meta = load_legal_corpus_meta()
    corpus_ver = str(corpus_meta.get("corpus_version", "2026.12.20-v2-audited"))
    cfg = LLMGatewayConfig()
    today_label = datetime.now().strftime("%d %b %Y").upper()
    today_iso = datetime.now().strftime("%Y-%m-%d")

    master_rows, _ = _render_master_endpoint_table(spec)
    detail_sections = _render_endpoint_details(spec)
    schema_appendix = _render_component_schemas(spec)

    sample_422_pydantic = json.dumps(
        {
            "detail": [
                {
                    "type": "less_than_equal",
                    "loc": ["body", "ar_delay_weeks"],
                    "msg": "Input should be less than or equal to 12",
                    "input": 20,
                }
            ]
        },
        ensure_ascii=False,
        indent=2,
    )
    sample_409_sla = json.dumps(
        {
            "detail": "Pre-Decision Blocking Lock (AC-08-03 SLA): review_date + disbursement_days (2 days) exceeds remaining days until need_date."
        },
        ensure_ascii=False,
        indent=2,
    )

    front_cover = render_front_cover(
        eyebrow=f"DELIVERABLE 07 · {today_label}",
        title_line1="Formal API",
        title_line2="Specification (REST v1)",
        subtitle_body=(
            "Auto-generated from live FastAPI OpenAPI 3.1.0 schemas — specifying all 12 REST endpoints, "
            "role-based security firewalls, 4-eyes governance locks, and tamper-evident SHA-256 audit contracts."
        ),
        pills=[
            f"OpenAPI {spec.get('openapi', '3.1.0')} (JSON + YAML)",
            f"{endpoint_count} REST Endpoints",
            f"{schema_count} Pydantic Schemas",
            "SHA-256 Audit Chain",
        ],
        card_title="Live REST v1 Contract · FastAPI Auto-Synced",
        card_badge=f"OPENAPI {spec.get('openapi', '3.1.0')}",
        preview_items=[
            ("GET /api/v1/cases/{sme_id}/analyze", "", "LAYER A+B", "26-week B(k), CFaR, Cold-Start ML & product ranking"),
            ("POST /api/v1/cases/{sme_id}/what-if", "post", "SIMULATION", "Deterministic invoice/macro shock + SHA-256 pinning"),
            ("POST /api/v1/cases/{sme_id}/chat", "ai", "AI AGENT", "Dual-persona Q&A, 8 read-only tools & fail-closed Critic"),
            ("POST /api/v1/cases/{sme_id}/review/decide", "gov", "4-EYES", "Maker ≠ Checker, hard SLA AC-08-03 & Re-Masking"),
        ],
        kpis=[
            ("", "Live Endpoints", f"{endpoint_count} REST v1", "100% synced with app.openapi()"),
            ("accent", "Data Contracts", f"{schema_count} Schemas", "Strict Pydantic validation"),
            ("danger", "Security Posture", "Zero Bypass", "IDOR 403 · SLA 409 · PII-First"),
        ],
        pillars=[
            ("", "LAYER A · CORE", "Deterministic Engine", "26-week cashflow B(k), Appendix A rules, R-18 MILP, R-19/R-19b gates — 0% LLM math."),
            ("ai", "LAYER B · AI & ML", "Cold-Start ML & RAG", "Cashflow health signals, effective-dated Legal RAG, and 8 read-only agent tools."),
            ("hitl", "LAYER C · GOVERNANCE", "4-Eyes & Audit Chain", "Decoupled C1/C2 consent, Maker ≠ Checker locks, and SHA-256 tamper-evident logs."),
        ],
        footer_doc_label="Deliverable 07 · Formal API Specification",
    )

    toc_page = render_toc_page(
        kicker="CASHCOMPASS TECHNICAL SPECIFICATION · TABLE OF CONTENTS",
        title="Contents & Specification Map",
        subtitle=(
            "Every endpoint signature, parameter constraint, and component schema in this document is generated "
            "directly from the live FastAPI application (backend/main.py) alongside machine-readable OpenAPI 3.1.0 JSON & YAML files."
        ),
        items=[
            ("01", "sec-1", "Document Control, Scope & 3-Layer Architecture", "Document metadata, local/cloud environments, protocol conventions, and Layer A/B/C separation.", "Overview"),
            ("02", "sec-2", "Security, Role Firewalls, HTTP Headers & NFRs", "Standard headers, RBAC & RAROC masking matrix, 6 measurable NFR groups, and Risk-Based HITL scope.", "Security"),
            ("03", "sec-3", "Governance State Machine & SHA-256 Audit Chain", "ReviewStatusEnum transitions, Monotonic Re-Masking, hash-chain formula, and 13 audited event types.", "Governance"),
            ("04", "sec-4", f"Master Endpoint Index ({endpoint_count} REST v1 Endpoints)", "Single-glance matrix mapping HTTP verbs, paths, tags, request/response schemas, and error codes.", "Index"),
            ("05", "sec-5", f"Detailed Endpoint Specifications (5.1 – 5.{endpoint_count})", "Complete inputs, validation bounds, business rules, error triggers, and live JSON examples for all 12 endpoints.", "Reference"),
            ("06", "sec-6", "HTTP Error Standards & Payload Structures", "Canonical 403, 404, 409, 422, and 429 error payloads, trigger conditions, and client recovery guidance.", "Errors"),
            ("07", "sec-7", "External System Interfaces & Sandbox Simulation", "Core Banking/SoR fallback, CIC C1/C2 gates, 3-tier LLM Gateway, Legal RAG, and Cold-Start ML boundaries.", "Integration"),
            ("08", "sec-8", f"Appendix: OpenAPI Component Schemas ({schema_count} Models)", "Alphabetical data dictionary auto-extracted from components.schemas (enums and object models).", "Appendix"),
        ],
        meta_callout_title="Machine-Readable OpenAPI Artifacts Included",
        meta_callout_body=(
            "This PDF is paired with VINfinity_API_Specification.openapi.yaml and VINfinity_API_Specification.openapi.json "
            f"(OpenAPI {spec.get('openapi', '3.1.0')}, Commit {commit_hash}, Prompt {PROMPT_VERSION}, Legal Corpus {corpus_ver})."
        ),
    )

    back_cover = render_back_cover(
        end_tag="END OF DOCUMENT · DELIVERABLE 07 (API SPECIFICATION)",
        closing_sub=(
            "From a 26-week liquidity radar to optimal financing paths — thank you for reviewing "
            "the CashCompass Formal API Specification."
        ),
        signoff_title="API Specification Sign-Off & Verification",
        signoff_badge=today_label,
        stats=[
            ("", "OpenAPI Standard", f"OpenAPI {spec.get('openapi', '3.1.0')}", "Paired JSON, YAML & Executive PDF"),
            ("", "Live Contract Coverage", f"{endpoint_count} Endpoints · {schema_count} Schemas", "100% auto-synced from FastAPI"),
            ("", "Security & Governance", "4-Eyes · IDOR · SLA 409", "Monotonic Re-Masking & SHA-256 chain"),
            ("accent", "Verified Source Commit", f"Commit {commit_hash}", f"Prompt {PROMPT_VERSION} · {today_iso}"),
        ],
        right_strip_label="OpenAPI Spec",
        right_strip_val="REST v1 · 12 Endpoints",
    )

    shared_css = build_shared_css("Deliverable #07 · API Specification")

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>CashCompass — Formal API Specification (Deliverable #07)</title>
  <style>
    {shared_css}

    .grid-3 {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin: 5px 0 9px;
    }}
    .card {{
      background: var(--mint-50);
      border: 1px solid var(--border);
      border-top: 3px solid var(--forest);
      border-radius: 7px;
      padding: 7px 9px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .card.layer-b {{ border-top-color: var(--gold); background: var(--gold-bg); }}
    .card.layer-c {{ border-top-color: var(--crimson); background: var(--crimson-bg); }}
    .card h4 {{ margin: 0 0 3px; font-size: 7.9pt; color: var(--forest); }}
    .card p {{ margin: 0; font-size: 7pt; color: #334155; }}
    .method {{
      display: inline-block;
      padding: 1.5px 5.5px;
      border-radius: 4px;
      font-weight: 800;
      font-size: 6.4pt;
      letter-spacing: 0.25px;
      color: #FFFFFF;
      font-family: "JetBrains Mono", "Consolas", monospace;
    }}
    .m-get {{ background: var(--emerald); }}
    .m-post {{ background: #1D5FA7; }}
    .err-pill {{
      display: inline-block;
      padding: 0.8px 4px;
      border-radius: 3px;
      font-size: 6.2pt;
      font-weight: 700;
      font-family: "JetBrains Mono", "Consolas", monospace;
      margin: 0.5px 1px;
    }}
    .e-403 {{ background: #FEE2E2; color: #991B1B; }}
    .e-404 {{ background: #E2E8F0; color: #334155; }}
    .e-409 {{ background: #FEF3C7; color: #92400E; }}
    .e-422 {{ background: #EDE9FE; color: #5B21B6; }}
    .e-429 {{ background: #FFEDD5; color: #9A3412; }}
    .loc-pill {{
      display: inline-block;
      padding: 1px 4px;
      border-radius: 3px;
      font-size: 6pt;
      font-weight: 700;
      font-family: "JetBrains Mono", "Consolas", monospace;
    }}
    .loc-path {{ background: #E3F5EC; color: #063729; }}
    .loc-query {{ background: #EFF6FF; color: #1E40AF; }}
    .loc-header {{ background: #FDF8EC; color: #92400E; }}
    .loc-body {{ background: #F3F0FF; color: #4C1D95; }}
    .ep-section {{
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 6px 8.5px 6px;
      margin-bottom: 8px;
      background: #FFFFFF;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .ep-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      background: var(--mint-50);
      border: 1px solid var(--border);
      border-left: 3.5px solid var(--forest);
      border-radius: 5px;
      padding: 3px 7px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    .ep-head-left {{ display: flex; align-items: center; gap: 6px; }}
    .ep-num {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-weight: 800;
      font-size: 7.5pt;
      color: var(--emerald);
    }}
    .ep-path {{
      font-size: 7.5pt;
      font-weight: 700;
      background: transparent;
      border: none;
      padding: 0;
      color: var(--forest);
    }}
    .ep-tag {{
      background: var(--forest);
      color: #FFFFFF;
      font-size: 5.8pt;
      font-weight: 700;
      padding: 1px 6.5px;
      border-radius: 99px;
      text-transform: uppercase;
      letter-spacing: 0.3px;
    }}
    .ep-title {{
      font-size: 8.1pt;
      font-weight: 800;
      color: var(--ink);
      margin: 3.5px 0 0.5px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    .ep-map {{
      font-size: 6.3pt;
      color: var(--muted);
      margin-bottom: 2.5px;
    }}
    .ep-desc {{ font-size: 6.7pt; margin: 1.5px 0 2.5px; line-height: 1.32; }}
    .ep-rules {{ font-size: 6.5pt; margin: 1.5px 0 3px; color: #334155; line-height: 1.3; }}
    .ep-out {{ font-size: 6.5pt; margin: 1px 0 3px; }}
    .sub-label {{
      font-size: 6.4pt;
      font-weight: 700;
      color: var(--slate);
      margin: 3px 0 1.5px;
      text-transform: uppercase;
      letter-spacing: 0.25px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    table.spec-tbl {{ font-size: 6.1pt; margin: 1.5px 0 3px; }}
    table.spec-tbl th {{ background: var(--slate); border-color: var(--slate); padding: 2px 3.8px; }}
    table.spec-tbl td {{ padding: 1.7px 3.8px; }}
    table.spec-tbl code {{ font-size: 5.85pt; padding: 0.3px 2px; }}
    table.err-mini {{ font-size: 6.1pt; margin: 1.5px 0 3px; }}
    table.err-mini th {{ background: #475569; border-color: #475569; padding: 1.8px 3.8px; }}
    table.err-mini td {{ padding: 1.6px 3.8px; }}
    .json-pair {{
      display: grid;
      grid-template-columns: minmax(0, 44fr) minmax(0, 56fr);
      gap: 5px;
      margin-top: 2.5px;
      width: 100%;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .json-col {{ min-width: 0; }}
    .json-single {{
      margin-top: 2.5px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .json-label {{
      font-size: 5.9pt;
      font-weight: 700;
      color: var(--forest);
      background: var(--mint-100);
      border: 1px solid var(--border);
      border-bottom: none;
      border-radius: 4px 4px 0 0;
      padding: 1.8px 5px;
    }}
    pre.json-pre {{
      margin: 0;
      background: #0F172A;
      color: #E2E8F0;
      border: 1px solid #1E293B;
      border-radius: 0 0 4px 4px;
      padding: 4px 6px;
      font-family: "JetBrains Mono", "Consolas", "Courier New", monospace;
      font-size: 5.45pt;
      line-height: 1.24;
      white-space: pre-wrap;
      word-break: break-word;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .enum-grid {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 5px;
      margin-bottom: 8px;
    }}
    .schema-card {{
      border: 1px solid var(--border);
      border-radius: 6px;
      overflow: hidden;
      margin-bottom: 7px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .schema-head {{
      background: var(--mint-100);
      padding: 3.5px 7px;
      border-bottom: 1px solid var(--border);
      font-weight: 700;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}
    .schema-head code {{
      background: transparent;
      border: none;
      font-size: 7.5pt;
      font-weight: 800;
      color: var(--forest);
    }}
    .schema-body {{ padding: 5px 7px; line-height: 1.65; }}
    .enum-val {{ margin-right: 4px; }}
    .tag-pill {{
      background: var(--gold);
      color: #2B1F03;
      border-radius: 99px;
      font-size: 5.9pt;
      font-weight: 800;
      padding: 1px 6px;
    }}
    .count-pill {{
      background: #FFFFFF;
      color: var(--slate);
      border: 1px solid var(--border);
      border-radius: 99px;
      font-size: 5.9pt;
      font-weight: 700;
      padding: 1px 6px;
    }}
    table.mini {{ margin: 0; font-size: 6.45pt; }}
    table.mini th {{ background: #2D5A4B; border-color: #2D5A4B; padding: 2.5px 4.5px; }}
    table.mini td {{ padding: 2px 4.5px; }}
    table.mini code {{ font-size: 6.2pt; }}
    .formula-box {{
      background: var(--mint-50);
      border: 1px solid var(--border);
      border-left: 3.5px solid var(--emerald);
      border-radius: 5px;
      padding: 5.5px 8px;
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 6.8pt;
      margin: 4px 0 7px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    table {{ table-layout: fixed; width: 100%; }}
    .compact-tbl {{ font-size: 6pt; table-layout: fixed; width: 100%; }}
    .compact-tbl th {{ padding: 3px 3.5px; }}
    .compact-tbl td {{ padding: 2.6px 3.5px; overflow-wrap: anywhere; word-break: break-word; }}
    .compact-tbl td.nowrap-code {{ white-space: normal; overflow-wrap: anywhere; word-break: break-word; }}
    .compact-tbl td.nowrap-code code {{ white-space: normal; overflow-wrap: anywhere; word-break: break-word; }}
    .compact-tbl td.mono, .compact-tbl .method {{ white-space: nowrap; word-break: normal; }}
    .compact-tbl code {{ font-size: 5.5pt; padding: 0.3px 2px; }}
    .compact-tbl .err-pill {{ font-size: 5.4pt; padding: 0.6px 2.8px; }}
  </style>
</head>
<body>
  {front_cover}
  {toc_page}

  <h2 id="sec-1">1. Document Control, Scope &amp; 3-Layer Architecture</h2>
  <h3>1.1. Document Control</h3>
  <table>
    <tbody>
      <tr>
        <th style="width:20%;">Document ID</th><td style="width:30%;"><code>CC-API-SPEC-1.0</code></td>
        <th style="width:20%;">Application Version</th><td style="width:30%;"><code>{html.escape(app_ver)}</code> (<code>{html.escape(health_obj.contract_mode)}</code>)</td>
      </tr>
      <tr>
        <th>Specification Standard</th><td>OpenAPI <code>{html.escape(str(spec.get("openapi", "3.1.0")))}</code> (JSON &amp; YAML paired)</td>
        <th>Prepared By</th><td>Team VINfinity · Topic 1 (VPBank)</td>
      </tr>
      <tr>
        <th>Prompt / Legal Corpus</th><td><code>{html.escape(PROMPT_VERSION)}</code> (<code>{html.escape(PROMPT_TEMPLATE_SHA256[:12])}…</code>) / <code>{html.escape(corpus_ver)}</code></td>
        <th>Source Commit / Date</th><td><code>{html.escape(commit_hash)}</code> · {today_iso}</td>
      </tr>
    </tbody>
  </table>

  <h3>1.2. Deployment Environments &amp; Protocol Conventions</h3>
  <table>
    <thead><tr><th style="width:24%;">Environment / Path</th><th style="width:34%;">Base URL / Endpoint</th><th style="width:42%;">Operational Notes</th></tr></thead>
    <tbody>
      <tr><td><strong>Local Development</strong></td><td><code>http://127.0.0.1:8000</code></td><td>FastAPI served via <code>uvicorn backend.main:app --reload</code>; backed by SQLite or 4-case demo fallback.</td></tr>
      <tr><td><strong>Cloud Demo (Render)</strong></td><td><code>https://cashcompass-api.onrender.com</code></td><td>Render Free Tier (sleeps after ~15 min, ~30–50s cold start); frontend switches offline ↔ live seamlessly.</td></tr>
      <tr><td><strong>Interactive Docs</strong></td><td><code>/docs</code> · <code>/openapi.json</code></td><td>Swagger UI and machine-readable OpenAPI schema auto-generated from FastAPI routes.</td></tr>
    </tbody>
  </table>
  <p><strong>General Conventions:</strong> Content-Type <code>application/json; charset=utf-8</code> · VND currency amounts are integers (Decimal <code>ROUND_HALF_UP</code>) · Business dates follow ISO <code>YYYY-MM-DD</code> (default <code>reference_date = 2026-12-03</code>) · Audit timestamps use UTC ISO-8601 · CORS allows <code>localhost:5173/3000</code>, <code>CORS_ALLOW_ORIGINS</code>, and regex <code>https://*.vercel.app</code>.</p>

  <h3>1.3. Three-Layer Architecture (Layer A + B + C)</h3>
  <div class="grid-3">
    <div class="card">
      <h4>Layer A — Deterministic Financial Core</h4>
      <p><code>src/core/</code>: 26-week cashflow <code>B(k)</code>, 10 Appendix A rules, multi-facility stacking <code>R-18</code> (SciPy MILP), Monte Carlo CFaR (P50/P90/P95), structural-loss gates <code>R-19/R-19b</code>, and <code>invoice_id/bill_id</code> What-If engine. <strong>0% LLM</strong> math.</p>
    </div>
    <div class="card layer-b">
      <h4>Layer B — Cold-Start ML &amp; AI Flow</h4>
      <p><code>src/ml/</code>: 12-month seasonality, Cashflow Health Score 0–100 (no CIC/BCTC), historical anomaly screening (<code>robust_mad</code>/<code>isolation_forest</code>). <code>src/agent/</code>: 8 read-only tools, Advisory/Critic, effective-dated Legal RAG.</p>
    </div>
    <div class="card layer-c">
      <h4>Layer C — Governance &amp; Compliance</h4>
      <p><code>backend/</code>: Decoupled C1/C2 consent, Right-to-Withdraw &amp; Monotonic Re-Masking, Maker ≠ Checker (<code>403</code>), Pre-Decision Lock (<code>409</code>), PII-First Masking, <code>verify_numbers()</code>, and SHA-256 hash-chained audit logs.</p>
    </div>
  </div>

  <h2 id="sec-2">2. Security, Role Firewalls, HTTP Headers &amp; 6 NFR Groups</h2>
  <h3>2.1. Standard HTTP Headers</h3>
  <table>
    <thead><tr><th style="width:21%;">Header</th><th style="width:10%;text-align:center;">Direction</th><th style="width:69%;">Purpose &amp; Enforcement Rules</th></tr></thead>
    <tbody>
      <tr><td><code>X-Actor-SME-ID</code></td><td class='center'>Request</td><td>Round 2 tenant simulation header (<code>O-12</code>; replaced by JWT/SSO in production). Filters <code>GET /cases</code>; on <code>{{sme_id}}</code> routes, a mismatch or whitespace-only value triggers <strong>HTTP 403</strong> and logs <code>IDOR_CROSS_TENANT_BLOCKED</code>.</td></tr>
      <tr><td><code>Idempotency-Key</code></td><td class='center'>Request</td><td>Supported on <code>/consent</code>, <code>/review/submit</code>, <code>/review/decide</code> (FIFO cache up to 256 keys). Same payload replays cached response; mismatched payload returns <strong>HTTP 409</strong>. Auto-cleared on consent withdrawal, resubmission, or Reject/Request Changes.</td></tr>
      <tr><td><code>X-Request-ID</code></td><td class='center'>Response</td><td>Trace identifier attached to every <code>/api/v1/*</code> response (auto-generates a 12-char UUID prefix if omitted by client).</td></tr>
      <tr><td><code>X-Process-Time-Ms</code></td><td class='center'>Response</td><td>Server processing time (ms) recorded by observability middleware on both normal responses and <code>HTTP 429</code>.</td></tr>
    </tbody>
  </table>

  <h3>2.2. Role-Based Access &amp; Data Firewall Matrix</h3>
  <table>
    <thead>
      <tr>
        <th style="width:22%;">Actor / State</th>
        <th style="width:16%;text-align:center;"><code>/analyze</code> &amp; <code>/report</code></th>
        <th style="width:14%;text-align:center;"><code>/what-if</code> &amp; <code>/call-note</code></th>
        <th style="width:18%;text-align:center;"><code>break_even_rate_pct</code> (9.77%)</th>
        <th style="width:30%;">Restrictions &amp; Protection Notes</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong><code>role=rm</code> / <code>credit_checker</code></strong></td><td class='center'>Full</td><td class='center'>Allowed</td><td class='center'>Visible (internal)</td><td>Full review access and VPBank benchmark comparison; strict 4-eyes <code>Maker ≠ Checker</code> enforced.</td></tr>
      <tr><td><strong><code>role=sme</code> (Pre-Approval)</strong></td><td class='center'><code>decision=null</code> / <strong>403</strong></td><td class='center'><strong>403 Forbidden</strong></td><td class='center'>Hidden</td><td>Strips internal credit fields (<code>nhom_no_cic</code>, <code>loai_tsbd</code>, etc.); blocks 4 credit tools in <code>/chat</code>.</td></tr>
      <tr><td><strong><code>role=sme</code> (Post-Approval)</strong></td><td class='center'>Full (filtered)</td><td class='center'>Allowed</td><td class='center'><code>null</code> (redacted)</td><td><code>mask_sme_decision()</code> nulls <code>9.77%</code> and strips internal break-even rate notes.</td></tr>
      <tr><td><strong><code>role=sme</code> + <code>self_service_consent</code></strong></td><td class='center'>Follows review state</td><td class='center'>Follows review state</td><td class='center'>Hidden</td><td>Unlocks explanatory context on <code>POST /chat</code> only, stateless (never mutates governance/audit).</td></tr>
    </tbody>
  </table>

  <h3>2.3. Six Non-Functional Requirement (NFR) Groups</h3>
  <table style="break-inside:avoid;page-break-inside:avoid;">
    <thead><tr><th style="width:19%;">NFR Group</th><th style="width:27%;">Target / Threshold</th><th style="width:54%;">Codebase Enforcement Mechanism</th></tr></thead>
    <tbody>
      <tr><td><strong>1. Security</strong></td><td>0 raw PII to LLM · 0 IDOR leaks</td><td>PII-First Masking, Gemini <code>store=False</code>, <code>X-Actor-SME-ID</code> (403), Multi-Turn Injection scanner, VPBank Red Lines #3/#4, RAROC &amp; pre-approval firewalls.</td></tr>
      <tr><td><strong>2. Reliability</strong></td><td>0 duplicate writes · Fail-closed</td><td><code>Idempotency-Key</code> deduplication, 3-tier fallback (Gemini → OpenAI → Deterministic Safety Net), 4-case fixture fallback when SQLite is absent.</td></tr>
      <tr><td><strong>3. Rate Limiting</strong></td><td><code>120</code> req/min/IP (<code>RATE_LIMIT_PER_MIN</code>)</td><td>60-second per-IP sliding window in middleware → returns <strong>HTTP 429</strong> with latency header.</td></tr>
      <tr><td><strong>4. Performance</strong></td><td>Core &lt; 2s · ML &lt; 50ms · AI &lt; 3s</td><td>In-memory deterministic engine + LLM timeout <code>{cfg.timeout_seconds}s</code> (retry <code>{cfg.max_retries}</code>) before Safety Net.</td></tr>
      <tr><td><strong>5. Observability</strong></td><td>100% responses traced</td><td>Every <code>/api/v1/*</code> response includes <code>X-Request-ID</code> and <code>X-Process-Time-Ms</code>.</td></tr>
      <tr><td><strong>6. Audit Integrity</strong></td><td><code>chain_valid = true</code> (100%)</td><td>SHA-256 hash-chained audit trail; PII-masked before hashing; logs valid answers, refusals, and SoR gaps.</td></tr>
    </tbody>
  </table>

  <div class="callout">
    <strong>Risk-Based HITL Scope (Aligned with BRD &amp; Business Flow):</strong> The target operating model distinguishes <strong>Standard</strong> cases (VPBank scope, CIC-1, 0 overdue, ≤ VND 5B, SLA cushion &gt; 3 days, baseline pricing → RM release with QA sampling) from <strong>Enhanced</strong> cases (Market scope, CIC ≥ 2, &gt; VND 5B, R-19/R-19b, urgent/alert flags → mandatory 4-eyes Checker approval). The current sandbox enforces <strong>4-eyes (Maker ≠ Checker)</strong> by default on all cases and never auto-approves loans or disburses funds (Law 32/2024/QH15 Art. 102(4)).
  </div>

  <h2 id="sec-3">3. Governance State Machine &amp; SHA-256 Audit Chain</h2>
  <h3>3.1. State Transitions (<code>ReviewStatusEnum</code>)</h3>
  <table>
    <thead>
      <tr>
        <th style="width:17%;">Target State</th>
        <th style="width:20%;">Trigger Endpoint</th>
        <th style="width:27%;">Preconditions</th>
        <th style="width:11%;text-align:center;"><code>advice_visible</code></th>
        <th style="width:25%;">Locking &amp; Monotonic Re-Masking</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><code>DRAFT</code></td><td>Init / <code>/consent</code></td><td>Default state of all 4 demo cases</td><td class='center'><code>false</code></td><td><code>revision=1</code>, <code>authority_generation=1</code>; SME sees cashflow only.</td></tr>
      <tr><td><code>PENDING_REVIEW</code></td><td><code>POST /review/submit</code></td><td>Active <code>customer_data</code> + <code>cic_app_c1</code>; R-19b verified; valid narrative</td><td class='center'><code>false</code></td><td>Freezes <code>frozen_fingerprint_sha256</code>; resubmission increments <code>revision</code> &amp; <code>generation</code>, clearing idempotency cache.</td></tr>
      <tr><td><code>APPROVED</code></td><td><code>POST /review/decide</code></td><td><code>Maker ≠ Checker</code>; matching FP/gen; SLA <code>AC-08-03</code>; R-19b; no backdate</td><td class='center'><code>true</code></td><td>Unlocks SME report (still masks RAROC <code>9.77%</code>). Valid until consent withdrawal or resubmission.</td></tr>
      <tr><td><code>REJECTED</code></td><td><code>POST /review/decide</code></td><td><code>Maker ≠ Checker</code> + mandatory rationale (<code>AC-08-01b</code>)</td><td class='center'><code>false</code></td><td>Keeps advice locked, clears idempotency cache, retains <code>prior_maker_ids</code>.</td></tr>
      <tr><td><code>CHANGES_REQUESTED</code></td><td><code>POST /review/decide</code></td><td><code>Maker ≠ Checker</code> + mandatory rationale (<code>AC-08-01b</code>)</td><td class='center'><code>false</code></td><td>Keeps advice locked, clears idempotency cache, awaits RM revision &amp; resubmission.</td></tr>
      <tr><td><code>CONSENT_WITHDRAWN</code></td><td><code>POST /consent</code> (<code>false</code>)</td><td>Revoking <code>customer_data</code> or <code>cic_app_c1</code></td><td class='center'><code>false</code></td><td>Increments <code>authority_generation</code>, clears idempotency; re-granting consent <strong>never</strong> restores prior approval.</td></tr>
    </tbody>
  </table>

  <h3>3.2. SHA-256 Audit Hash Chain &amp; 13 Audited Events</h3>
  <div class="formula-box">
    prev_hash(1) = "0" × 64 &nbsp;|&nbsp; entry_hash(n) = SHA256(canonical_json({{seq, timestamp, actor_id, action, sme_id, payload_summary, prev_hash}}))
  </div>
  <p style="font-size:7pt;">
    <strong>Governance Events (8):</strong>
    <code>CONSENT_GRANTED</code> · <code>CONSENT_WITHDRAWN</code> · <code>WHAT_IF_SIMULATED</code> · <code>CALL_NOTE_PARSED</code> ·
    <code>REVIEW_SUBMITTED</code> · <code>REVIEW_APPROVE</code> · <code>REVIEW_REJECT</code> · <code>REVIEW_REQUEST_CHANGES</code><br/>
    <strong>Security &amp; AI Flow Events (5):</strong>
    <code>AI_CHAT_ANSWERED</code> · <code>AI_CHAT_REFUSED_INJECTION</code> · <code>AI_CHAT_REFUSED_CROSS_TENANT</code> ·
    <code>AI_QUERY_UNANSWERED_LOGGED</code> · <code>IDOR_CROSS_TENANT_BLOCKED</code>
  </p>

  <div class="page-break"></div>
  <h2 id="sec-4">4. Master Endpoint Index ({endpoint_count} REST v1 Endpoints)</h2>
  <table class="compact-tbl">
    <thead>
      <tr>
        <th style="width:5%;text-align:center;">Sec</th>
        <th style="width:7%;text-align:center;">Verb</th>
        <th style="width:24%;">Path</th>
        <th style="width:9.5%;">Tag</th>
        <th style="width:19.5%;">Summary</th>
        <th style="width:12%;">Request</th>
        <th style="width:12%;">Response 200</th>
        <th style="width:11%;">Error Codes</th>
      </tr>
    </thead>
    <tbody>
      {master_rows}
    </tbody>
  </table>

  <div class="page-break"></div>
  <h2 id="sec-5">5. Detailed Endpoint Specifications (5.1 – 5.{endpoint_count})</h2>
  <p class="muted-note">All parameter tables, validation bounds, and response types are extracted automatically from <code>app.openapi()</code>. JSON examples reflect actual runtime payloads across the 4 canonical cases (<code>SME0009</code>, <code>SME1091</code>, <code>SME0007</code>, <code>SME1338</code>); native field keys (e.g., <code>pham_vi_tu_van</code>, <code>message_vi</code>) are preserved verbatim to match the live API contract.</p>
  {detail_sections}

  <h2 id="sec-6">6. HTTP Error Standards &amp; Payload Structures</h2>
  <div class="json-pair">
    <div class="json-col">
      <div class="json-label">Business / Security Error Payload (403 · 404 · 409 · 422 · 429)</div>
      <pre class="json-pre">{html.escape(sample_409_sla)}</pre>
    </div>
    <div class="json-col">
      <div class="json-label">Pydantic Schema Validation Error (HTTPValidationError · 422)</div>
      <pre class="json-pre">{html.escape(sample_422_pydantic)}</pre>
    </div>
  </div>

  <table>
    <thead>
      <tr>
        <th style="width:8%;text-align:center;">Code</th>
        <th style="width:24%;">Applicable Endpoints</th>
        <th style="width:44%;">Exact Trigger Conditions</th>
        <th style="width:24%;">Recommended Client Handling</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td class='center'><span class='err-pill e-403'>403</span></td>
        <td><code>/analyze</code>, <code>/report</code>, <code>/what-if</code>, <code>/call-note</code>, <code>/chat</code>, <code>/audit</code>, <code>/consent</code>, <code>/review/decide</code></td>
        <td>IDOR (<code>X-Actor-SME-ID != sme_id</code> or blank); <code>Maker = Checker</code> (NFKC/zero-width/casefold normalized across <code>prior_maker_ids</code>); or <code>role=sme</code> accessing <code>/report</code>, <code>/what-if</code>, <code>/call-note</code> while <code>advice_visible=false</code>.</td>
        <td>Do not auto-retry. Show access-lock notice, require independent Checker, or await approval.</td>
      </tr>
      <tr>
        <td class='center'><span class='err-pill e-404'>404</span></td>
        <td>All endpoints taking <code>{{sme_id}}</code> or <code>scenario_id</code></td>
        <td>Unknown <code>sme_id</code> in SQLite / 4-case fallback fixtures, or non-existent <code>scenario_id</code> in session store.</td>
        <td>Verify case identifier or recreate scenario via <code>POST /what-if</code>.</td>
      </tr>
      <tr>
        <td class='center'><span class='err-pill e-409'>409</span></td>
        <td><code>/consent</code>, <code>/review/submit</code>, <code>/review/decide</code></td>
        <td><code>Idempotency-Key</code> mismatch; missing <code>customer_data + cic_app_c1</code> consent; unverified <code>r19b_a01_verified=true</code> on R-19b case; status ≠ <code>PENDING_REVIEW</code>; backdated <code>review_date &lt; reference_date</code>; missing Reject/Changes rationale (<strong>AC-08-01b</strong>); stale fingerprint/generation; hard SLA breach <strong>AC-08-03</strong>.</td>
        <td>Reload <code>GET /analyze</code> to refresh fingerprint/state; surface exact SLA or R-19b blocker to RM/Checker.</td>
      </tr>
      <tr>
        <td class='center'><span class='err-pill e-422'>422</span></td>
        <td>Endpoints with query/body; <code>/what-if</code>; <code>/review/submit</code></td>
        <td>Pydantic schema error (numeric bounds, string length, enum); blank/invisible <code>maker_id/checker_id</code>; invalid <code>invoice_id/bill_id</code> (<code>selector_error</code>); narrative containing credit-approval language or unverified figures (<strong>AC-08-04a</strong> / <code>verify_numbers()</code>).</td>
        <td>Display <code>detail</code> message so the user corrects input parameters or submission narrative.</td>
      </tr>
      <tr>
        <td class='center'><span class='err-pill e-429'>429</span></td>
        <td>All <code>/api/v1/*</code> endpoints</td>
        <td>Exceeds 60-second per-IP sliding window limit (<code>RATE_LIMIT_PER_MIN</code>, default <code>120</code>).</td>
        <td>Back off / wait 60s before retrying; preserve <code>X-Request-ID</code> for support logs.</td>
      </tr>
    </tbody>
  </table>

  <h2 id="sec-7">7. External System Interfaces &amp; Sandbox Simulation</h2>
  <table>
    <thead>
      <tr>
        <th style="width:21%;">System / Component</th>
        <th style="width:14%;text-align:center;">MVP Mode</th>
        <th style="width:24%;">Module / Data Source</th>
        <th style="width:41%;">Behavior, Constraints &amp; Production Roadmap</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Core Banking / SoR Data</strong></td>
        <td class='center'>Simulated (Local)</td>
        <td><code>working_capital.sqlite</code> + <code>src/core/fallback_fixtures.py</code></td>
        <td>1,350 synthetic competition profiles (26-week cashflow, AR/AP, statements). Auto-falls back to 4 canonical demo cases if SQLite is absent. Production: VPBank T24/Way4 integration.</td>
      </tr>
      <tr>
        <td><strong>CIC (Gates C1 &amp; C2)</strong></td>
        <td class='center'>Gate-Simulated</td>
        <td>SQLite CIC records + <code>ConsentState</code></td>
        <td><code>cic_app_c1</code> is mandatory before preliminary review submission; <code>cic_legal_c2</code> models formal legal authorization for Stage 6 appraisal (live CIC deferred to pilot).</td>
      </tr>
      <tr>
        <td><strong>3-Tier LLM Gateway</strong></td>
        <td class='center'>Live + Fallback</td>
        <td><code>src/agent/llm_gateway.py</code></td>
        <td>Primary: <code>{html.escape(cfg.gemini_model)}</code> (<code>store=False</code>); Fallback: <code>{html.escape(cfg.openai_model)}</code>; Safety Net: <code>deterministic_fallback</code> (or <code>CASHCOMPASS_LLM_MODE=deterministic</code>). All prompts pass PII-First Masking; production requires PDPL 91/2025 Art. 20–21 DPIA/TIA filing (A05).</td>
      </tr>
      <tr>
        <td><strong>Versioned Legal RAG</strong></td>
        <td class='center'>Local Corpus</td>
        <td><code>knowledge/legal_corpus.json</code> (<code>{html.escape(corpus_ver)}</code>)</td>
        <td>Effective-date filtered (<code>effective_from / effective_to</code>, incl. Decree 254/2026 replacing Decree 70/2025 from <code>2026-07-01</code>); no legal fine-tuning; exact <code>doc_id</code> exemption only in <code>verify_numbers()</code>.</td>
      </tr>
      <tr>
        <td><strong>Local Cold-Start ML</strong></td>
        <td class='center'>Live (Cold-Start)</td>
        <td><code>src/ml/</code></td>
        <td>Never overrides <code>B(k)</code> or Appendix A rules (P0 Invariance). Zero real default labels → no fabricated PD/AUC/SHAP claims. Adaptive ML gated behind Data Sufficiency &amp; Champion–Challenger checks.</td>
      </tr>
    </tbody>
  </table>

  <div class="callout danger">
    <strong>Disclaimer &amp; Scope Boundary (Case §6.4 · O-12):</strong> All figures in this specification derive from the <strong>synthetic dataset</strong> provided for Hack4Biz 2026. The <code>X-Actor-SME-ID</code> header and fixed <code>reference_date</code> are Round 2 simulation controls (production requires JWT/SSO and server business clock). This API supports advisory analysis and advisory-release approval only — it <strong>never</strong> approves loans, guarantees interest rates, signs credit contracts, or disburses funds.
  </div>

  <div class="page-break"></div>
  <h2 id="sec-8">8. Appendix: OpenAPI Component Schemas ({schema_count} Models)</h2>
  <p class="muted-note">100% auto-generated from <code>components.schemas</code> of <code>backend.main.app.openapi()</code> (alphabetical order). Column <strong>Req</strong> = Required.</p>
  {schema_appendix}

  {back_cover}
</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_HTML.parent.mkdir(parents=True, exist_ok=True)

    spec = enrich_openapi_spec(app.openapi())
    OUT_JSON.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_YAML.write_text(
        yaml.safe_dump(spec, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    _, endpoint_count = _render_master_endpoint_table(spec)
    schema_count = len(spec.get("components", {}).get("schemas", {}))
    commit_hash = _git_short_hash()
    TMP_HTML.write_text(build_html(spec, endpoint_count, commit_hash), encoding="utf-8")

    browser = _find_browser()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF.resolve()}",
        TMP_HTML.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not OUT_PDF.exists() or OUT_PDF.stat().st_size == 0:
        raise RuntimeError(
            f"PDF export failed (code={res.returncode}): {res.stderr or res.stdout}"
        )

    print(f"ENDPOINTS: {endpoint_count} | SCHEMAS: {schema_count}")
    print(f"COMMIT: {commit_hash} | PROMPT: {PROMPT_VERSION} | CORPUS: {load_legal_corpus_meta().get('corpus_version')}")
    print(f"OK: {OUT_JSON} ({OUT_JSON.stat().st_size} bytes)")
    print(f"OK: {OUT_YAML} ({OUT_YAML.stat().st_size} bytes)")
    print(f"OK: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
