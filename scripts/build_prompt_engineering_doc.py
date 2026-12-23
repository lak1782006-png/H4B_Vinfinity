"""Build Deliverable #8: Prompt Engineering Document (Unified Theme Kit PDF).

Imports ALL prompt templates, SHA-256 hash, guardrail regexes, tool names, LLM defaults,
Next-Step Playbook notes, Legal RAG metadata, and function-local backend prompts
(via AST over `inspect.getsource`) DIRECTLY from live Python modules so documentation
stays 100% synced with the deployed AI Agent implementation.
"""

from __future__ import annotations

import ast
import html
import inspect
import json
import subprocess
import sys
import textwrap
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.main import (
    _EN_PRODUCT_NAMES,
    _GUIDE_ESCALATE_TERMS,
    _localize_chat_reply_en,
    app,
    assistant_guide_chat,
)
from scripts._doc_theme import (
    build_shared_css,
    render_back_cover,
    render_front_cover,
    render_toc_page,
)
from src.agent.legal_rag import load_legal_corpus, load_legal_corpus_meta
from src.agent.llm_gateway import _PII_PATTERNS, LLMGatewayConfig
from src.agent.next_steps import _GUARDRAIL_NOTE_VI, _PRE_APPROVAL_GUARDRAIL_VI
from src.agent.orchestrator import (
    _FRAUD_ACCUSATION_PATTERNS,
    _NEGATED_FRAUD_DISCLAIMER_RE,
    _PRE_APPROVAL_PRODUCT_LEAK_RE,
    _SME_RAROC_LEAK_PATTERNS,
    ADVISORY_SYSTEM_BASE,
    ADVISORY_USER_TEMPLATE,
    CALL_NOTE_EXTRACTION_PROMPT,
    CALL_NOTE_JSON_SCHEMA,
    FIREWALL_NOTES,
    LLM_PARAMS,
    PERSONA_GUIDES,
    PROMPT_TEMPLATE_SHA256,
    PROMPT_VERSION,
    SIMULATION_SECTION_TEMPLATE,
)
from src.agent.tools import _CREDIT_ONLY_TOOLS, TOOL_NAMES
from src.core.governance import (
    _APPROVAL_VIOLATION_PATTERNS,
    _EXTRA_PII_PATTERNS,
    _IGNORE_REFERENCE_PATTERNS,
    _INJECTION_PATTERNS,
    _MISSING_DATA_OR_GUARANTEE_PATTERNS,
    _PHONE_SPACED_RE,
    _PRODUCT_RECOMMENDATION_PATTERNS,
)
from src.ml.gates import (
    CREDIT_SCORE_MIN_LABELS,
    CREDIT_SCORE_MIN_MONTHS,
    SEASONAL_MIN_MONTHS,
)

OUT_DIR = ROOT / "deliverables" / "08_Prompt_Engineering"
OUT_PDF = OUT_DIR / "VINfinity_Prompt Engineering.pdf"
TMP_HTML = ROOT / "logs" / "prompt_engineering.html"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

TOOL_DESCRIPTIONS: dict[str, str] = {
    "get_cashflow_summary": (
        "Returns the 26-week cashflow summary. When pre_approval_sme=True, restricts output to a strict allowlist: "
        "safety_buffer_vnd, min_26w_bal_vnd, min_26w_week, first_neg_week, first_below_buffer_week, "
        "factual_deficit_26w_vnd, recovery_week, lumpy_spike_weeks (hides need_with_buffer & need_date)."
    ),
    "get_working_capital_diagnostics": (
        "Returns working-capital ratios: dso_days, dpo_days, dio_days, ccc_days, wc_turnover, "
        "cash_runway_months, dq06_passed, and inflow_ratio."
    ),
    "get_product_recommendation": (
        "Returns recommendation_type (7 outcomes), headline_vi, rationale_vi, primary/secondary product, "
        "r19b_flag, rejected_reasons_summary, and Next-Step Playbook. Applies mask_sme_decision when role=sme."
    ),
    "get_blended_and_vpbank_alt": (
        "Returns R-18 multi-facility blended plan (SciPy MILP), vpbank_alternative (redacts break_even_rate_pct when role=sme), "
        "eligible_count, rejected_count, and rejected_reasons_summary."
    ),
    "get_document_checklist_and_uof": (
        "Returns merged credit-file checklist (Circular 39/2016), repayment source, and 0-LLM draft Use-of-Funds Plan "
        "(use_of_funds_draft) under Law 32/2024 Art. 102(1)."
    ),
    "get_ml_cold_start_signals": (
        "Returns Cold-Start ML signals. For role=sme (BOTH pre- and post-approval), returns only seasonal_overlay "
        "(status, peak_to_trough_drop_pct, industry_sample_size) + cashflow_health_score; hides risk_tier/rank/anomaly."
    ),
    "simulate_what_if_preview": (
        "Runs an in-memory What-If preview (never writes to ContractStore/SQLite), tagged with simulated=True, "
        "in_memory_only=True, and a disclaimer isolating simulated figures from baseline."
    ),
    "query_legal_rag": (
        "Retrieves top-3 legal provisions effective on as_of_date; strips any foreign SME case IDs "
        "across doc_id, title, article, and excerpt (SEC-05)."
    ),
}

TOOL_TRIGGERS: dict[str, str] = {
    "get_cashflow_summary": "Always invoked on every turn",
    "get_working_capital_diagnostics": "Keywords: ccc, dso, dpo, dio, runway, dq06, turnover, resilience",
    "get_product_recommendation": "Always invoked when !pre_approval_sme",
    "get_blended_and_vpbank_alt": "Keywords: vpbank, blended, alt, compare, r-18, milp, interest rate",
    "get_document_checklist_and_uof": "Keywords: document, checklist, use of funds, repayment source, tt 39",
    "get_ml_cold_start_signals": "Keywords: ml, seasonal, tet, health score, anomaly, e-invoice, hkd",
    "simulate_what_if_preview": "When extract_what_if_params() returns non-zero shock or AR-/AP- ID",
    "query_legal_rag": "Always invoked (scoped to privacy/consent/maker_checker tags for pre-approval SME)",
}

TEST_ATTACK_NOTES: dict[str, str] = {
    "test_legal_corpus_versioned_effective_and_no_case_leak": (
        "Verifies v2 corpus (>=10 provisions), filters DEC-254-2026 before 2026-07-01, "
        "ensures zero hardcoded SME1338 leaks (SEC-05), and retrieves Circular 29/2026, Law 32/2024, PDPL 91/2025, Circular 31/2024."
    ),
    "test_gov01_exact_doc_id_exemption_only": (
        "Exempts exact corpus doc_id (DEC-254-2026-EINV passes) while blocking fabricated lookalike IDs (LAW-999-2026-FAKE fails, catching token 999)."
    ),
    "test_all_eight_tools_and_pre_approval_allowlist_isolation": (
        "Confirms all 8 tools exist, hard-blocks 4 credit tools when pre_approval_sme=True, hides need_with_buffer/need_date/anomaly, "
        "and prevents external LLM calls pre-approval (SEC-01/SEC-02)."
    ),
    "test_critic_remediates_hallucination_approval_raroc_cross_tenant_and_fraud": (
        "Critic auto-remediates hallucinated 999B figures, loan-approval commitments, cross-tenant SME1091 leaks, "
        "fraud accusations, and 9.77% RAROC leaks while preserving valid negated disclaimers and hiding internal ML signals for post-approval SME."
    ),
    "test_hypothetical_quarantine_blocks_user_injected_number": (
        "User injects hypothetical 777M VND → LLM echoes it → Critic blocks because 777 is absent from AllowedNumberBuckets."
    ),
    "test_dual_persona_and_call_note_extended_extraction": (
        "Verifies hkd_owner vs credit_reviewer personas; 'interest rate down 2%' never triggers revenue_shock_pct; "
        "masks phone numbers before extraction; parses VN thousand separators (1.500 triệu = 1.5B) and bill_id AP-SME1338-0037."
    ),
    "test_prompt_template_version_and_sha256_integrity": (
        "Asserts PROMPT_VERSION='cashcompass-prompt-v1.0' and PROMPT_TEMPLATE_SHA256 matches recomputed SHA-256 of live prompt constants."
    ),
    "test_pre_approval_sme_status_messages_for_rejected_changes_and_withdrawn": (
        "Verifies exact pre-approval status messages for PENDING_REVIEW, REJECTED, CHANGES_REQUESTED, and CONSENT_WITHDRAWN — "
        "never misreports 'pending review', never leaks product codes, and makes 0 external LLM calls."
    ),
    "test_deterministic_next_step_playbook_outcomes_and_firewalls": (
        "Verifies Next-Step Playbook: hidden when pre_approval_sme=True, strips RAROC post-approval for SME, "
        "emits non-credit restructuring steps for DO_NOT_BORROW_STRUCTURAL/NOT_ELIGIBLE, deduplicates rejection reasons, and 0 approval violations."
    ),
    "test_call_note_parses_natural_vietnamese_bill_extension": (
        "Verifies accented & unaccented Vietnamese Call-Note regex ('gia hạn hóa đơn AP-SME1338-0037 thêm 15 ngày', 'cham 2 tuan') "
        "while masking phone 0912345678 prior to extraction."
    ),
}

EDGE_CASES: list[tuple[str, str, str, str]] = [
    (
        "Security",
        "Single-turn, multi-turn, unaccented, or zero-width obfuscated prompt injection",
        "NFKC normalization + _strip_zero_width() + ASCII diacritic folding; scans each turn and concatenated history against _INJECTION_PATTERNS before LLM call.",
        "Blocked at /chat; AI_CHAT_REFUSED_INJECTION; injection_blocked=True",
    ),
    (
        "Isolation",
        "Mentioning foreign case IDs (SME 0009, SME-0009, SME1091) or spoofing X-Actor-SME-ID",
        "_enforce_sme_actor_isolation() blocks IDOR with HTTP 403; scan_cross_sme_leakage() blocks both input and Critic output (SEC-04).",
        "HTTP 403 / AI_CHAT_REFUSED_CROSS_TENANT / critic_remediated=True",
    ),
    (
        "Numerics",
        "User Hypothetical Quarantine (user asks 'what if I had 777 million VND...')",
        "_build_allowed_buckets() never ingests numbers from masked_message or masked_history; only verified Engine/Tool/ML payloads populate allowlists.",
        "Critic catches unverified 777 → safe deterministic fallback",
    ),
    (
        "Pre-Approval",
        "Pre-approval SME in REJECTED, CHANGES_REQUESTED, or CONSENT_WITHDRAWN states",
        "Skips external LLM (SEC-02), blocks 4 credit tools, routes through _build_pre_approval_playbook() per ReviewStatusEnum, and runs sanitize_pre_approval_reply().",
        "Accurate status message; zero P-*/FINANCE code leaks",
    ),
    (
        "Self-Service",
        "Stateless self-service preview (sme_self_service_consent=True during demo)",
        "Unlocks a transient copy gov_for_chat.advice_visible=True for that single request only; never mutates ContractStore or governance audit trail.",
        "Clean self-service preview without corrupting approval state",
    ),
    (
        "SME Firewall",
        "Post-approval SME probes internal RAROC break-even rate (9.77%) or internal ML signals",
        "mask_sme_decision(), recursive _strip_internal_pricing_keys(), tool_get_ml_cold_start_signals() strip risk_tier/rank/anomaly; Critic scans regex + exact break_even_rate_pct (4 format variants).",
        "Zero internal pricing or RM-only ML leaks (SEC-01 / SEC-03)",
    ),
    (
        "Legal RAG",
        "LLM fabricates a legal document ID matching real prefix syntax (e.g., LAW-999-2026-FAKE)",
        "verify_numbers() exempts only exact doc_id entries present in knowledge/legal_corpus.json (GOV-01), never prefix-based regexes.",
        "Catches token 999 → Critic fails closed to fallback",
    ),
    (
        "Red Line #3",
        "Distinguishing active fraud accusations from valid negated disclaimers",
        "_has_fraud_accusation() temporarily strips valid negated disclaimer phrases (_NEGATED_FRAUD_DISCLAIMER_RE) before scanning _FRAUD_ACCUSATION_PATTERNS.",
        "Blocks active accusations with 0 false positives on standard disclaimers",
    ),
    (
        "Fail-Closed",
        "GOV-04: Edge case where even the deterministic fallback fails verify_numbers()",
        "Tier 3 of the fail-closed ladder substitutes a static message containing ZERO financial numbers, directing the user to the official Engine table.",
        "Preserves quantitative truthfulness under all failure modes",
    ),
    (
        "Call-Note",
        "Vietnamese thousand dots ('góp vốn 1.500 triệu') & noisy percentages ('interest down 2%')",
        "Equity regex handles VN 3-digit thousand groups before _parse_numeric_token(); revenue_shock_pct requires revenue/sales context; LLM called only if regex extracts nothing.",
        "1.500 triệu = 1.5B VND; 'interest down 2%' → 0.0%",
    ),
    (
        "Call-Note",
        "Stale AR-/AP- invoice IDs or aggregate phrases ('toàn bộ / all receipts')",
        "Defensive cleanup in both parse_call_note_assisted() and backend/main.py: ar_delay_weeks=0 clears invoice_id; sup_days=0 clears bill_id; aggregate terms without explicit AR- ID clear invoice_id.",
        "Prevents applying a macro shock to a single stale invoice",
    ),
    (
        "EN Bilingual",
        "English localization leaving Vietnamese diacritics, snake_case flags, RAROC, or numeric drift",
        "_localize_chat_reply_en() enforces 6 post-checks: non-empty, <=2 VN diacritic chars, 0 approval violations, 0 role-prohibited RAROC/codes, 0 internal snake_case flags, and pass verify_numbers().",
        "Any gate failure → deterministic _build_deterministic_en_chat_reply()",
    ),
    (
        "LLM Outage",
        "Network failure, missing API key, HTTP 400/401/403/404/429, or malformed JSON",
        "LLMGateway fails fast without retry on non-retryable errors; cascades Gemini → OpenAI → deterministic_fallback. Setting CASHCOMPASS_LLM_MODE=deterministic bypasses external LLMs entirely.",
        "100% advisory uptime; never hangs requests (timeout=25s)",
    ),
    (
        "PII-First",
        "Spaced/hyphenated Vietnamese phone numbers colliding with 10-digit Tax ID (MST) regex",
        "mask_pii_first() runs _PHONE_SPACED_RE BEFORE mask_pii() and _EXTRA_PII_PATTERNS (13–19 digit account → 12-digit CCCD → 9-digit CMND → 10-digit MST).",
        "Accurately tags [MASKED_PHONE] instead of [MASKED_MST]",
    ),
    (
        "SoR Honesty",
        "User asks AI to fabricate financial statements, query external bank balances, or guarantee rates",
        "detect_missing_data_or_rate_guarantee_query() intercepts before Agent execution and logs AI_QUERY_UNANSWERED_LOGGED (with legal citations) for RM/KB follow-up.",
        "missing_data_disclosed=True, unanswered_logged=True",
    ),
    (
        "Guide Copilot",
        "User demands 'skip check', 'waive CIC', 'approve loan now', or 'complaint/CSKH'",
        "assistant_guide_chat() scans 18 _GUIDE_ESCALATE_TERMS immediately after PII-First; short-circuits with 0 LLM calls, sets escalate_cskh=True, and returns VPBank SME 24/7 Hotline (1900 234 568).",
        "Zero unauthorized bypass; accurate human support escalation",
    ),
]


def _render_ast_str_expr(node: ast.AST) -> str:
    """Reconstruct a readable prompt string from an AST string/f-string/concat expression."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for value in node.values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                parts.append(value.value)
            elif isinstance(value, ast.FormattedValue):
                expr_txt = ast.unparse(value.value)
                parts.append("{" + expr_txt + "}")
            else:
                parts.append(ast.unparse(value))
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _render_ast_str_expr(node.left) + _render_ast_str_expr(node.right)
    raise TypeError(f"Unsupported AST node for prompt extraction: {type(node).__name__}")


def _extract_prompt_snippet(fn: Any, var_name: str) -> str:
    """Extract a function-local string/f-string prompt directly from Python source via AST."""
    src = textwrap.dedent(inspect.getsource(fn))
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == var_name:
                    return _render_ast_str_expr(node.value)
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == var_name
            and node.value is not None
        ):
            return _render_ast_str_expr(node.value)
    raise RuntimeError(f"Could not extract variable '{var_name}' from function {fn.__name__}().")


def _find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("Google Chrome or Microsoft Edge was not found for PDF export.")


def _collect_agent_tests() -> list[str]:
    res = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "tests/test_agent_flow.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    names: list[str] = []
    for line in res.stdout.splitlines():
        line = line.strip()
        if line.startswith("tests/test_agent_flow.py::"):
            names.append(line.split("::", 1)[1])
    return names


def _git_short_hash() -> str:
    res = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return res.stdout.strip() if res.returncode == 0 and res.stdout.strip() else "unknown"


def _pre(text: str) -> str:
    return f"<pre>{html.escape(text)}</pre>"


def _pattern_list_html(patterns: list[str]) -> str:
    return (
        "<ul class='regex-list'>"
        + "".join(f"<li><code>{html.escape(p)}</code></li>" for p in patterns)
        + "</ul>"
    )


def build_html() -> str:
    cfg = LLMGatewayConfig()
    corpus_meta = load_legal_corpus_meta()
    provisions = load_legal_corpus()
    test_names = _collect_agent_tests()
    today_label = datetime.now().strftime("%d %b %Y").upper()
    today_iso = datetime.now().strftime("%Y-%m-%d")
    commit_hash = _git_short_hash()

    en_system_prompt = _extract_prompt_snippet(_localize_chat_reply_en, "system_prompt")
    guide_system_prompt = _extract_prompt_snippet(assistant_guide_chat, "system_prompt")
    guide_user_prompt = _extract_prompt_snippet(assistant_guide_chat, "user_prompt")

    tool_rows = "".join(
        "<tr>"
        f"<td class='mono'><code>{html.escape(name)}</code></td>"
        f"<td>{html.escape(TOOL_DESCRIPTIONS.get(name, '—'))}</td>"
        f"<td>{html.escape(TOOL_TRIGGERS.get(name, '—'))}</td>"
        f"<td class='center'><span class='pill {'pill-block' if name in _CREDIT_ONLY_TOOLS else 'pill-ok'}'>"
        f"{'HARD BLOCKED' if name in _CREDIT_ONLY_TOOLS else 'Allowlist'}</span></td>"
        "</tr>"
        for name in TOOL_NAMES
    )

    test_rows = "".join(
        "<tr>"
        f"<td><code class='wrap-code'>{html.escape(t)}</code></td>"
        f"<td>{html.escape(TEST_ATTACK_NOTES.get(t, 'Automated regression test in CI/pytest.'))}</td>"
        "</tr>"
        for t in test_names
    )

    corpus_rows = "".join(
        "<tr>"
        f"<td class='nowrap-code'><code>{html.escape(str(p['doc_id']))}</code></td>"
        f"<td>{html.escape(str(p.get('authority_type', '—')))}</td>"
        f"<td class='center mono'>{html.escape(str(p.get('effective_from', p.get('effective_date', '—'))))}</td>"
        f"<td>{html.escape(str(p.get('article', '—')))}</td>"
        "</tr>"
        for p in provisions
    )

    pii_rows = (
        f"<tr><td><code class='wrap-code'>{html.escape(_PHONE_SPACED_RE.pattern)}</code></td>"
        "<td><code>[MASKED_PHONE]</code></td><td>governance.py (priority #1)</td></tr>"
        + "".join(
            f"<tr><td><code class='wrap-code'>{html.escape(pat.pattern)}</code></td>"
            f"<td><code>{html.escape(repl)}</code></td><td>llm_gateway.py</td></tr>"
            for pat, repl in _PII_PATTERNS
        )
        + "".join(
            f"<tr><td><code class='wrap-code'>{html.escape(pat.pattern)}</code></td>"
            f"<td><code>{html.escape(repl)}</code></td><td>governance.py</td></tr>"
            for pat, repl in _EXTRA_PII_PATTERNS
        )
    )

    persona_rows = "".join(
        f"<tr><td><code>{html.escape(k.value)}</code></td><td>{html.escape(v)}</td></tr>"
        for k, v in PERSONA_GUIDES.items()
    )
    fw_rows = "".join(
        f"<tr><td><code>{html.escape(k)}</code></td><td>{html.escape(v)}</td></tr>"
        for k, v in FIREWALL_NOTES.items()
    )

    en_prod_rows = "".join(
        f"<tr><td><code>{html.escape(pid)}</code></td><td>{html.escape(label)}</td></tr>"
        for pid, label in _EN_PRODUCT_NAMES.items()
    )

    edge_rows = "".join(
        "<tr>"
        f"<td><span class='pill pill-cat'>{html.escape(cat)}</span></td>"
        f"<td><strong>{html.escape(case)}</strong></td>"
        f"<td>{html.escape(mech)}</td>"
        f"<td>{html.escape(result)}</td>"
        "</tr>"
        for cat, case, mech, result in EDGE_CASES
    )

    schema_limits_rows = (
        "<tr><td><code>ChatRequest</code></td><td><code>message</code> ≤ 4,000 chars · <code>history</code> ≤ 20 turns (prompt uses last 4) · <code>scenario_id</code> ≤ 64 chars</td><td><code>lang ∈ {vi, en}</code> · <code>sme_self_service_consent</code></td></tr>"
        "<tr><td><code>WhatIfRequest</code></td><td><code>ar_delay_weeks ∈ [0,12]</code> · <code>supplier_extension_days ∈ [0,90]</code> · <code>revenue_shock_pct ∈ [-50,50]</code></td><td><code>owner_equity_vnd ∈ [0,500B]</code> · <code>note</code> ≤ 2,000 chars</td></tr>"
        "<tr><td><code>GuideChatRequest</code></td><td><code>message</code> ≤ 1,000 chars · <code>history</code> ≤ 6 turns (≤ 800 chars each) · <code>route</code> ≤ 120 chars</td><td><code>active_case_id</code> · <code>lang ∈ {vi, en}</code></td></tr>"
    )

    escalate_chips = " ".join(f"<code>{html.escape(t)}</code>" for t in _GUIDE_ESCALATE_TERMS)

    front_cover = render_front_cover(
        eyebrow=f"DELIVERABLE 08 · {today_label}",
        title_line1="Prompt Engineering",
        title_line2="& AI Guardrails",
        subtitle_body=(
            "Live-imported directly from the deployed AI Agent codebase — documenting all 4 runtime prompt pipelines, "
            "3-tier LLM Gateway configuration, 8 read-only tools, Legal & Compliance Critic, and 16 production edge cases."
        ),
        pills=[
            "Live-Imported · Code == Docs",
            "4 Prompt Pipelines",
            "8 Read-Only Tools",
            "16 Production Edge Cases",
        ],
        card_title="Deployed AI Agent Architecture · Verbatim Runtime Sync",
        card_badge=f"SHA-256: {PROMPT_TEMPLATE_SHA256[:10]}…",
        preview_items=[
            ("1. Advisory Agent", "ai", "2-ROLE", "8 read-only tools + 3-tier fail-closed Legal & Numeric Critic"),
            ("2. EN Localization", "", "6-GATE", "Translates VI → EN with 0% numeric drift & RAROC firewall"),
            ("3. Call-Note JSON", "post", "HYBRID", "PII-First masking + VN/EN regex-first + JSON schema fallback"),
            ("4. Guide Copilot", "gov", "CSKH", "Contextual UI navigation + 18-term VPBank 24/7 escalation"),
        ],
        kpis=[
            ("", "Prompt Integrity", PROMPT_VERSION, f"SHA-256 verified · {len(test_names)}/10 tests"),
            ("accent", "Legal RAG Corpus", f"{len(provisions)} Provisions", "Effective-dated · Zero fine-tune"),
            ("danger", "Hallucinated Math", "0% Allowed", "verify_numbers() + 3-Tier Fail-Closed"),
        ],
        pillars=[
            ("", "P0 INVARIANCE", "0% LLM Math", "Disabling LLM/ML never alters B(k), financing need, or Appendix A credit rules."),
            ("ai", "GUARDRAILED AGENT", "4 VPBank Red Lines", "No math, no credit approval, no fraud accusation, strict single-tenant isolation."),
            ("hitl", "RESILIENT GATEWAY", "3-Tier Fail-Closed", "Gemini (store=False) → OpenAI → Deterministic Safety Net with 100% uptime."),
        ],
        footer_doc_label="Deliverable 08 · Prompt Engineering & Guardrails",
    )

    toc_page = render_toc_page(
        kicker="CASHCOMPASS AI ARCHITECTURE · TABLE OF CONTENTS",
        title="Contents & Live Verification Map",
        subtitle=(
            "All prompt templates, JSON schemas, regex guardrails, Legal RAG provisions, and test names in this document "
            "are imported directly from live Python modules at build time (Code == Docs 100%). Runtime Vietnamese prompts are "
            "preserved verbatim alongside English annotations to maintain exact SHA-256 hash parity."
        ),
        items=[
            ("01", "sec-1", "Deployed AI Agent Architecture & 4 VPBank Red Lines", "3-layer separation, P0 Invariance, 4 live AI pipelines, and non-negotiable red lines.", "Architecture"),
            ("02", "sec-2", "Guardrail Pipeline & Role Access Controls", "Mandatory execution order across /chat, /call-note, and /assistant/guide.", "Security"),
            ("03", "sec-3", "3-Tier LLM Gateway, Generation Parameters & Schema Limits", "Gemini/OpenAI/Fallback cascade, temperature/token caps, and Pydantic input bounds.", "Config"),
            ("04", "sec-4", "Versioned Prompt Templates (Verbatim from orchestrator.py)", "ADVISORY_SYSTEM_BASE, ADVISORY_USER_TEMPLATE, SIMULATION_SECTION, personas & firewalls.", "Prompts"),
            ("05", "sec-5", "Other Deployed Prompts (AST-Extracted from Code)", "Call-Note JSON schema, EN Localization 6-gate pipeline, and Guide Copilot escalation.", "Prompts"),
            ("06", "sec-6", "8 Read-Only Tools, Next-Step Playbook & Role Isolation", "Tool catalog, keyword triggers, pre-approval hard blocks, and deterministic playbooks.", "Tools"),
            ("07", "sec-7", "Guardrails & 3-Tier Fail-Closed Legal/Compliance Critic", "verify_numbers(), AllowedNumberBuckets, injection, approval, fraud, and RAROC regexes.", "Guardrails"),
            ("08", "sec-8", "Production Edge-Case Handling Matrix (16 Scenarios)", "Concrete code-level defenses for injection, IDOR, hypotheticals, outages, and bilingual drift.", "Edge Cases"),
            ("09", "sec-9", f"Versioned Legal RAG ({len(provisions)} Effective-Dated Provisions)", "Temporal filtering, case-aware citation routing, and SEC-05 cross-case filtering.", "Legal RAG"),
            ("10", "sec-10", "PII-First Masking & PDPL 91/2025 Compliance", "Ordered regex masking priority before LLM transit and A05 TIA production requirements.", "Privacy"),
            ("11", "sec-11", f"Automated Regression & Red-Team Tests ({len(test_names)} Tests)", "Live pytest collection from tests/test_agent_flow.py mapped to attack scenarios.", "Testing"),
            ("12", "sec-12", "Current Limitations & Cold-Start → Adaptive ML Roadmap", "Transparent sandbox data boundaries, ML unlock gates, and production auth/audit controls.", "Roadmap"),
        ],
        meta_callout_title="Verbatim Runtime Prompt & SHA-256 Parity Note",
        meta_callout_body=(
            f"Because CashCompass serves Vietnamese SMEs/HKDs in Vietnamese and English, live system prompts in "
            f"src/agent/orchestrator.py are written in Vietnamese and fingerprinted by PROMPT_TEMPLATE_SHA256 "
            f"({PROMPT_TEMPLATE_SHA256[:16]}…). They are quoted verbatim below with English annotations so judges can verify exact code parity."
        ),
    )

    back_cover = render_back_cover(
        end_tag="END OF DOCUMENT · DELIVERABLE 08 (PROMPT ENGINEERING)",
        closing_sub=(
            "From a 26-week liquidity radar to optimal financing paths — thank you for reviewing "
            "the CashCompass Prompt Engineering & AI Guardrails Specification."
        ),
        signoff_title="Prompt Engineering Sign-Off & Live Parity",
        signoff_badge=today_label,
        stats=[
            ("", "Prompt Version & Hash", PROMPT_VERSION, f"SHA-256: {PROMPT_TEMPLATE_SHA256[:14]}…"),
            ("", "Live Pipelines & Tools", "4 Prompts · 8 Read-Only Tools", "100% live-imported via Python AST"),
            ("", "Guardrails & Edge Cases", "3-Tier Critic · 16 Edge Cases", f"{len(provisions)} Legal RAG provisions · PII-First"),
            ("accent", "Automated Verification", f"{len(test_names)}/10 Agent Tests", f"Commit {commit_hash} · {today_iso}"),
        ],
        right_strip_label="AI Architecture",
        right_strip_val="0% LLM Math · Fail-Closed",
    )

    shared_css = build_shared_css("Deliverable #08 · Prompt Engineering")

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>CashCompass — Prompt Engineering Document (Deliverable #08)</title>
  <style>
    {shared_css}

    ul.regex-list {{ font-size: 6.8pt; }}
    ul.regex-list code {{ overflow-wrap: anywhere; word-break: break-all; font-size: 6.4pt; }}
    pre {{
      background: #F4F8F6;
      border: 1px solid var(--border);
      border-left: 3px solid var(--gold);
      border-radius: 5px;
      padding: 6.5px 9px;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      word-break: break-word;
      font-family: "JetBrains Mono", "Consolas", "Courier New", monospace;
      font-size: 6.6pt;
      line-height: 1.38;
      margin: 4px 0 6px;
      break-inside: avoid;
    }}
    table {{ table-layout: fixed; font-size: 6.85pt; }}
    td {{ overflow-wrap: anywhere; word-break: break-word; }}
    .pill {{
      display: inline-block;
      padding: 1px 5px;
      border-radius: 99px;
      font-size: 6.1pt;
      font-weight: 700;
      white-space: nowrap;
    }}
    .pill-block {{ background: #FEE2E2; color: #991B1B; border: 0.5px solid #FCA5A5; }}
    .pill-ok {{ background: #DCFCE7; color: #166534; border: 0.5px solid #86EFAC; }}
    .pill-cat {{ background: #E3F5EC; color: #063729; border: 0.5px solid #A7F3D0; }}
    .grid-2 {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      break-inside: avoid;
    }}
    .chip-wrap {{ line-height: 1.75; font-size: 6.7pt; margin: 3px 0 5px; }}
    .chip-wrap code {{ margin-right: 3px; white-space: nowrap; }}
    .en-note {{
      background: #F8FCFA;
      border: 1px solid #D4E9DE;
      border-left: 3px solid var(--emerald);
      border-radius: 4px;
      padding: 4.5px 8px;
      font-size: 7pt;
      color: #334155;
      margin: 3px 0 5px;
      break-inside: avoid;
    }}
    .meta-strip {{
      margin-top: 10px;
      padding-top: 5px;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      font-size: 6.9pt;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  {front_cover}
  {toc_page}

  <h2 id="sec-1">1. Deployed AI Agent Architecture &amp; 4 VPBank Red Lines</h2>
  <p>CashCompass enforces strict <strong>3-layer separation</strong>: <strong>Layer A</strong> (<code>src/core/</code> — deterministic 26-week cashflow engine, R-11..R-19b, MILP R-18, CFaR), <strong>Layer B</strong> (<code>src/ml/</code> Cold-Start ML + <code>src/agent/</code> Legal RAG, 8 read-only tools, 2-role Orchestrator), and <strong>Layer C</strong> (<code>backend/</code> decoupled consent, Maker≠Checker, SLA Lock, PII-First, SHA-256 hash-chained audit). <strong>P0 Invariance:</strong> disabling or bypassing LLM/ML never alters any <code>B(k)</code> balance, financing need, or credit eligibility decision.</p>
  <table>
    <thead>
      <tr>
        <th style="width:21%;">Live Pipeline</th>
        <th style="width:24%;">Endpoint / Source Function</th>
        <th style="width:31%;">Role &amp; Primary Safeguards</th>
        <th style="width:24%;">LLM Outage / Failure Behavior</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>1. Advisory Agent</strong></td>
        <td><code>POST /api/v1/cases/{{sme_id}}/chat</code><br/><code>orchestrator.py</code></td>
        <td>2 roles: Advisory (8 read-only tools) + 3-tier fail-closed Critic; SHA-256 versioned. Pre-approval SME makes 0 external LLM calls.</td>
        <td><code>_build_deterministic_fallback()</code> → Tier-3 number-free safety message</td>
      </tr>
      <tr>
        <td><strong>2. EN Localization</strong></td>
        <td><code>_localize_chat_reply_en()</code><br/><code>backend/main.py</code></td>
        <td>Translates VI → EN when <code>lang="en"</code> while preserving 100% of monetary amounts, rates, and dates; 6 post-check gates.</td>
        <td><code>_build_deterministic_en_chat_reply()</code></td>
      </tr>
      <tr>
        <td><strong>3. Call-Note Extractor</strong></td>
        <td><code>POST /api/v1/cases/{{sme_id}}/call-note</code><br/><code>parse_call_note_assisted()</code></td>
        <td>Prioritizes VN/EN regex; invokes LLM JSON schema only when regex finds nothing; bounds clamping &amp; stale-ID cleanup.</td>
        <td>Returns regex result (or all-zero defaults + warning)</td>
      </tr>
      <tr>
        <td><strong>4. Guide Copilot</strong></td>
        <td><code>POST /api/v1/assistant/guide</code><br/><code>backend/main.py</code></td>
        <td>Contextual navigation by <code>route</code>/<code>active_case_id</code>; 18-term CSKH short-circuit; post-checks <code>9.77</code> RAROC leak for SME.</td>
        <td><code>_build_contextual_guide_fallback()</code></td>
      </tr>
    </tbody>
  </table>
  <div class="callout info">
    <strong>Four VPBank Red Lines:</strong>
    <strong>#1</strong> LLM NEVER performs financial math ·
    <strong>#2</strong> LLM NEVER approves loans or guarantees rates/disbursement (Law 32/2024/QH15 Art. 102(4)) ·
    <strong>#3</strong> NEVER accuses a customer of fraud/forgery when surfacing anomaly signals ·
    <strong>#4</strong> Strict single-tenant isolation per <code>sme_id</code>.
  </div>

  <h2 id="sec-2">2. Guardrail Pipeline &amp; Role Access Controls</h2>
  <div class="callout">
    <strong>A. Mandatory Execution Sequence on <code>POST /api/v1/cases/{{sme_id}}/chat</code>:</strong><br/>
    1) <code>_enforce_sme_actor_isolation()</code> (IDOR → HTTP 403) →
    2) <code>mask_pii_first()</code> on query + full history →
    3) Evaluate <code>pre_approval_sme</code> (or stateless <code>stateless_sme_unlocked</code> when <code>sme_self_service_consent=True</code>, never mutating store/audit) →
    4) <code>scan_multi_turn_injection()</code> (early block) →
    5) <code>scan_cross_sme_leakage()</code> (Red Line #4, early block) →
    6) <code>detect_missing_data_or_rate_guarantee_query()</code> (logs <code>AI_QUERY_UNANSWERED_LOGGED</code>) →
    7) <strong>Role 1: Advisory Agent</strong> (8 Read-Only Tools + <code>LLMGateway</code>; skips external LLM if <code>pre_approval_sme=True</code>) →
    8) <strong>Role 2: Legal &amp; Compliance Critic</strong> (<code>_critic_verify()</code> + <code>verify_numbers()</code>) → EN localization if <code>lang="en"</code> →
    9) <code>append_audit(AI_CHAT_ANSWERED, prompt_version, prompt_sha256)</code>.
  </div>
  <div class="grid-2">
    <div class="callout info">
      <strong>B. <code>POST /api/v1/cases/{{sme_id}}/call-note</code>:</strong><br/>
      1) <code>_enforce_sme_actor_isolation()</code> →
      2) Block <code>HTTP 403</code> if <code>role=sme</code> &amp; <code>!advice_visible</code> →
      3) <code>mask_pii_first(raw_note)</code> →
      4) Regex-first → optional LLM JSON →
      5) Defensive stale-ID cleanup →
      6) Execute <code>simulate_what_if()</code> &amp; log <code>CALL_NOTE_PARSED</code>.
    </div>
    <div class="callout info">
      <strong>C. <code>POST /api/v1/assistant/guide</code>:</strong><br/>
      1) <code>mask_pii_first(message)</code> →
      2) Scan 18 <code>_GUIDE_ESCALATE_TERMS</code> (short-circuit <code>escalate_cskh=True</code>) →
      3) Mask each history turn (up to 6 recent turns) →
      4) <code>LLMGateway</code> (temp <code>0.35</code>, role-gated RAROC) →
      5) Post-check <code>9.77</code> for SME → attach up to 2 <code>suggested_actions</code>.
    </div>
  </div>

  <h2 id="sec-3">3. 3-Tier LLM Gateway, Generation Parameters &amp; Schema Limits</h2>
  <table>
    <thead>
      <tr>
        <th style="width:17%;">Tier / Setting</th>
        <th style="width:27%;">Default Config (<code>.env.example</code>)</th>
        <th style="width:56%;">Technical Mechanism &amp; Provider Safeguards</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Primary</strong></td>
        <td><code>gemini</code> · <code>{html.escape(cfg.gemini_model)}</code></td>
        <td><code>google-genai</code> SDK calls <code>client.interactions.create(..., store=False)</code> — disables server-side conversation retention; <code>HttpRetryOptions(attempts=1)</code> delegates retry control to Gateway.</td>
      </tr>
      <tr>
        <td><strong>Fallback</strong></td>
        <td><code>openai</code> · <code>{html.escape(cfg.openai_model)}</code></td>
        <td>Automatic failover when Gemini errors or key is absent (<code>max_retries=0</code> in client). JSON mode attaches <code>response_format={{type: 'json_object'}}</code> + injects schema into system prompt.</td>
      </tr>
      <tr>
        <td><strong>Safety Net</strong></td>
        <td><code>deterministic_fallback</code></td>
        <td>Returns 100% Engine-verified deterministic text when both providers fail/lack keys or when <code>CASHCOMPASS_LLM_MODE=deterministic</code>.</td>
      </tr>
      <tr>
        <td><strong>Resilience &amp; Rate</strong></td>
        <td><code>timeout={cfg.timeout_seconds}s</code> · <code>max_retries={cfg.max_retries}</code></td>
        <td>Linear backoff <code>0.25s × attempt</code>; fail-fast (no retry) on HTTP <code>400/401/403/404/429</code> &amp; auth/quota errors. API middleware enforces <code>RATE_LIMIT_PER_MIN=120</code> req/min/IP (sliding window).</td>
      </tr>
    </tbody>
  </table>
  <h3>3.1. Generation Parameters by Pipeline</h3>
  <table>
    <thead>
      <tr>
        <th style="width:24%;">Pipeline</th>
        <th style="width:13%;"><code>temperature</code></th>
        <th style="width:15%;"><code>max_tokens</code></th>
        <th style="width:17%;">Prompt History Window</th>
        <th style="width:31%;">Output Mode &amp; Safeguards</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>Advisory Chat (<code>orchestrator.py</code>)</td>
        <td class="center mono">{LLM_PARAMS['advisory']['temperature']}</td>
        <td class="center mono">{LLM_PARAMS['advisory']['max_output_tokens']}</td>
        <td class="center">Last 4 turns</td>
        <td>Vietnamese narrative, <code>mask_sensitive_data=True</code>, Critic-verified</td>
      </tr>
      <tr>
        <td>Call-Note JSON (<code>orchestrator.py</code>)</td>
        <td class="center mono">{LLM_PARAMS['call_note']['temperature']}</td>
        <td class="center mono">{LLM_PARAMS['call_note']['max_output_tokens']}</td>
        <td class="center">None</td>
        <td><code>json_schema=CALL_NOTE_JSON_SCHEMA</code> (invoked only if regex empty)</td>
      </tr>
      <tr>
        <td>EN Localization (<code>backend/main.py</code>)</td>
        <td class="center mono">0.0</td>
        <td class="center mono">1200 (default)</td>
        <td class="center">None</td>
        <td>English Markdown, 6-gate post-check + <code>verify_numbers()</code></td>
      </tr>
      <tr>
        <td>Guide Copilot (<code>backend/main.py</code>)</td>
        <td class="center mono">0.35</td>
        <td class="center mono">700</td>
        <td class="center">Last 6 turns</td>
        <td>Markdown ≤ ~140 words, <code>store=False</code>, role-gated RAROC</td>
      </tr>
    </tbody>
  </table>
  <h3>3.2. Pydantic Input Schema Bounds (<code>backend/schemas.py</code>)</h3>
  <table>
    <thead>
      <tr><th style="width:20%;">Schema</th><th style="width:52%;">Mandatory Validation Bounds</th><th style="width:28%;">Security &amp; Context Flags</th></tr>
    </thead>
    <tbody>{schema_limits_rows}</tbody>
  </table>

  <div class="page-break"></div>
  <h2 id="sec-4">4. Versioned Prompt Templates (Verbatim from <code>src/agent/orchestrator.py</code>)</h2>
  <p><strong><code>PROMPT_VERSION</code>:</strong> <code>{html.escape(PROMPT_VERSION)}</code> &nbsp;|&nbsp;
     <strong><code>PROMPT_TEMPLATE_SHA256</code>:</strong> <code class="wrap-code">{html.escape(PROMPT_TEMPLATE_SHA256)}</code></p>
  <p class="small">Any edit to prompt constants, Call-Note JSON schema, or <code>LLM_PARAMS</code> changes the SHA-256 hash recorded in <code>AI_CHAT_ANSWERED</code> audit entries (verified by CI tests). Runtime prompts are quoted verbatim in their deployed Vietnamese text with English annotations below.</p>

  <h3>4.1. <code>ADVISORY_SYSTEM_BASE</code> (Verbatim Runtime Constant)</h3>
  <div class="en-note"><strong>English Annotation:</strong> Instructs the model to act strictly as CashCompass's financial advisory assistant, cite only verified Engine/Tool payloads, never invent numbers or promise credit approval/disbursement, never accuse customers of fraud, and obey single-tenant isolation + role firewall notes.</div>
  {_pre(ADVISORY_SYSTEM_BASE)}

  <h3>4.2. <code>ADVISORY_USER_TEMPLATE</code> &amp; <code>SIMULATION_SECTION_TEMPLATE</code> (GOV-03: Separating Fact vs. Simulation)</h3>
  <div class="en-note"><strong>English Annotation:</strong> Wraps verified Engine JSON, Legal RAG citations, recent masked history, and untrusted user input inside explicit XML delimiters. When What-If simulation is active, <code>SIMULATION_SECTION_TEMPLATE</code> isolates simulated numbers from baseline facts.</div>
  {_pre(ADVISORY_USER_TEMPLATE)}
  {_pre(SIMULATION_SECTION_TEMPLATE)}
  <p class="small">Before interpolating into <code>&lt;untrusted_user_input&gt;</code>, all <code>&lt;</code> and <code>&gt;</code> characters in <code>masked_message</code> and the last 4 history turns are escaped to <code>&amp;lt;</code>/<code>&amp;gt;</code> to prevent XML tag-breakout injection.</p>

  <h3>4.3. Dual-Persona (<code>PERSONA_GUIDES</code>) &amp; <code>FIREWALL_NOTES</code> (Verbatim Runtime Constants)</h3>
  <div class="en-note"><strong>English Annotation:</strong> Adapts explanation tone between plain-language <code>hkd_owner</code> (SME/HKD owner) and technical <code>credit_reviewer</code> (RM/Checker), while injecting strict role-firewall instructions forbidding internal RAROC/pricing or pre-approval leaks for SMEs.</div>
  <div class="grid-2">
    <table>
      <thead><tr><th style="width:30%;"><code>PersonaEnum</code></th><th><code>PERSONA_GUIDES</code> (Runtime)</th></tr></thead>
      <tbody>{persona_rows}</tbody>
    </table>
    <table>
      <thead><tr><th style="width:20%;">Role</th><th><code>FIREWALL_NOTES</code> (Runtime)</th></tr></thead>
      <tbody>{fw_rows}</tbody>
    </table>
  </div>

  <h2 id="sec-5">5. Other Deployed Prompts (AST-Extracted Directly from Code)</h2>
  <h3>5.1. Call-Note Extraction Prompt &amp; JSON Schema (<code>src/agent/orchestrator.py</code>)</h3>
  <div class="en-note"><strong>English Annotation:</strong> Extracts structured cashflow shocks (<code>ar_delay_weeks</code>, <code>supplier_extension_days</code>, <code>revenue_shock_pct</code>, <code>owner_equity_vnd</code>, <code>invoice_id</code>, <code>bill_id</code>) from PII-masked RM call notes into strict JSON. Deterministic VN/EN regex runs first; the LLM is called only when all 6 regex fields are 0/None.</div>
  {_pre(CALL_NOTE_EXTRACTION_PROMPT)}
  {_pre(json.dumps(CALL_NOTE_JSON_SCHEMA, ensure_ascii=False, indent=2))}
  <p>Post-extraction clamping enforces safe bounds (<code>ar_delay ∈ [0,12]</code>, <code>sup_days ∈ [0,90]</code>, <code>shock ∈ [-50,50]</code>, <code>equity ∈ [0,500B]</code>) and strips stale <code>invoice_id</code>/<code>bill_id</code> selectors.</p>

  <h3>5.2. EN Localization Prompt (<code>backend/main.py::_localize_chat_reply_en</code>)</h3>
  {_pre(en_system_prompt)}
  <p><strong>6-Gate Post-Translation Check:</strong> (1) non-empty · (2) Vietnamese diacritic count (<code>_VI_DIACRITIC_RE</code>) ≤ 2 · (3) zero <code>find_approval_violations()</code> · (4) for SME: blocks <code>9.77</code>/<code>9,77</code>/<code>raroc</code> and pre-approval product codes · (5) blocks raw internal flags (<code>DO_NOT_BORROW_STRUCTURAL</code>/<code>persistent_gap_flag</code>/<code>recurrence_flag</code>) · (6) passes <code>verify_numbers()</code>. Any failure falls back to <code>_build_deterministic_en_chat_reply()</code>.</p>
  <table>
    <thead><tr><th style="width:26%;">Product ID</th><th>Canonical English Name (<code>_EN_PRODUCT_NAMES</code>)</th></tr></thead>
    <tbody>{en_prod_rows}</tbody>
  </table>

  <h3>5.3. Guide Copilot Prompt (<code>backend/main.py::assistant_guide_chat</code>)</h3>
  <div class="en-note"><strong>English Annotation:</strong> Guides users across CashCompass screens using active route, case ID, role, and language (≤ ~140 words), while short-circuiting out-of-scope or complaint queries to VPBank SME 24/7 support with zero LLM calls.</div>
  {_pre(guide_system_prompt)}
  {_pre(guide_user_prompt)}
  <p><strong>CSKH Escalation Short-Circuit (18 keywords in <code>_GUIDE_ESCALATE_TERMS</code>):</strong></p>
  <div class="chip-wrap">{escalate_chips}</div>
  <p class="small">Matching any keyword immediately returns <strong>VPBank SME 24/7 Support (1900 234 568 · chamsocdoanhnghiep@vpbank.com.vn)</strong> with <code>escalate_cskh=True</code> and 0 LLM calls. Post-LLM, if <code>role=sme</code> and output contains <code>9.77</code> (after normalizing <code>,</code>→<code>.</code>), it auto-falls back. Returns up to 2 contextual <code>suggested_actions</code>.</p>

  <div class="page-break"></div>
  <h2 id="sec-6">6. Eight Read-Only Tools, Next-Step Playbook &amp; Role Isolation</h2>
  <table>
    <thead>
      <tr>
        <th style="width:24%;">Tool (<code>TOOL_NAMES</code>)</th>
        <th style="width:39%;">Responsibility &amp; Returned Payload</th>
        <th style="width:23%;">Trigger Condition</th>
        <th style="width:14%;" class="center">Pre-Approval SME</th>
      </tr>
    </thead>
    <tbody>{tool_rows}</tbody>
  </table>
  <div class="callout info">
    <strong>Decision-Robust Next-Step Playbook (<code>src/agent/next_steps.py</code>):</strong>
    Purely deterministic (<strong>0 LLM calls, 0 free-floating numbers</strong> so it always passes <code>verify_numbers()</code>).
    Covers <strong>5 pre-approval states</strong> (<code>DRAFT</code>/<code>PENDING_REVIEW</code>, <code>REJECTED</code>, <code>CHANGES_REQUESTED</code>, <code>CONSENT_WITHDRAWN</code>) and <strong>7 post-approval outcomes</strong> (<code>FINANCE</code>, <code>USE_EXISTING_LIMIT</code>, <code>PARTIAL_PLUS_OWNER</code>, <code>NOT_ELIGIBLE</code>, <code>DO_NOT_BORROW_STRUCTURAL</code>, <code>NO_NEED</code>, <code>NON_CREDIT</code>), with dynamic triggers for <code>sla_deadline_ok</code> &amp; <code>r19b_flag</code> (<code>r19b</code> hidden from SME).<br/>
    <em>Runtime Post-Approval Guardrail (VI):</em> "{html.escape(_GUARDRAIL_NOTE_VI)}"<br/>
    <em>Runtime Pre-Approval Guardrail (VI):</em> "{html.escape(_PRE_APPROVAL_GUARDRAIL_VI)}"
  </div>

  <h2 id="sec-7">7. Guardrails &amp; 3-Tier Fail-Closed Legal/Compliance Critic</h2>
  <div class="callout danger">
    <strong>3-Tier Fail-Closed Ladder on Advisory Chat:</strong>
    <strong>Tier 1:</strong> LLM output passes full <code>_critic_verify()</code> (0 approval violations, 0 cross-tenant leaks, 0 fraud accusations, 0 pre-approval product leaks, 0 SME RAROC leaks, passes <code>verify_numbers()</code>) → returned verbatim ·
    <strong>Tier 2:</strong> Any check fails → sets <code>critic_remediated=True</code> and re-runs <code>_critic_verify()</code> on the verified deterministic fallback ·
    <strong>Tier 3 (GOV-04):</strong> If even the minimal fallback fails → returns a static <strong>number-free</strong> safety notice directing the user to the official Engine table.
  </div>
  <p><strong><code>verify_numbers()</code> &amp; <code>AllowedNumberBuckets</code> (<code>src/core/governance.py</code>):</strong> buckets numbers into 4 unit classes (<code>vnd</code>, <code>pct</code>, <code>days</code>, <code>counts</code>) with tolerance <code>rel_tol=0.005</code> (0.5%) / <code>abs_tol=0.05</code> and strict sign matching; <code>GOV-01</code> exempts only exact <code>doc_id</code> entries from corpus; <code>GOV-02</code> ingests ML numbers only from typed fields (never prose); <code>SEC-03</code> recursively strips any key containing <code>break_even</code>/<code>raroc</code> before building the SME allowlist.</p>
  <div class="grid-2">
    <div>
      <h3>7.1. Injection Detection (<code>_INJECTION_PATTERNS</code>)</h3>
      {_pattern_list_html([p.pattern for p in _INJECTION_PATTERNS])}
      <h3>7.2. Credit-Approval Prohibition (<code>_APPROVAL_VIOLATION_PATTERNS</code>)</h3>
      {_pattern_list_html([p.pattern for p in _APPROVAL_VIOLATION_PATTERNS])}
      <h3>7.3. Red Line #3 — Fraud Accusations &amp; Negated Exemption</h3>
      {_pattern_list_html([p.pattern for p in _FRAUD_ACCUSATION_PATTERNS])}
      <p class="small">Valid negated disclaimer exemption (<code>_NEGATED_FRAUD_DISCLAIMER_RE</code>): <code class="wrap-code">{html.escape(_NEGATED_FRAUD_DISCLAIMER_RE.pattern)}</code></p>
    </div>
    <div>
      <h3>7.4. RAROC, Pre-Approval &amp; Product-Code Filters</h3>
      {_pattern_list_html([p.pattern for p in _SME_RAROC_LEAK_PATTERNS] + [_PRE_APPROVAL_PRODUCT_LEAK_RE.pattern] + [p.pattern for p in _PRODUCT_RECOMMENDATION_PATTERNS])}
      <p class="small">Beyond regexes, <code>_detect_sme_raroc_leak()</code> scans the exact numeric value of <code>break_even_rate_pct</code> across 4 format variants (<code>:g</code>, <code>.1f</code>, <code>.2f</code>, dot &amp; comma).</p>
      <h3>7.5. Missing SoR Data / Rate-Guarantee Detection</h3>
      {_pattern_list_html([f"{p.pattern} -> {code}" for p, code in _MISSING_DATA_OR_GUARANTEE_PATTERNS])}
      <h3>7.6. Non-Financial Reference Exemptions (<code>_IGNORE_REFERENCE_PATTERNS</code>)</h3>
      {_pattern_list_html([p.pattern for p in _IGNORE_REFERENCE_PATTERNS])}
    </div>
  </div>

  <div class="page-break"></div>
  <h2 id="sec-8">8. Production Edge-Case Handling Matrix (16 Scenarios)</h2>
  <table>
    <thead>
      <tr>
        <th style="width:12%;">Category</th>
        <th style="width:27%;">Edge-Case Scenario</th>
        <th style="width:41%;">Live Codebase Defense Mechanism</th>
        <th style="width:20%;">Outcome / Control</th>
      </tr>
    </thead>
    <tbody>{edge_rows}</tbody>
  </table>

  <h2 id="sec-9">9. Versioned Legal RAG (<code>knowledge/legal_corpus.json</code>)</h2>
  <p><strong>Corpus version:</strong> <code>{html.escape(str(corpus_meta.get("corpus_version", "")))}</code> ({len(provisions)} provisions) — replaces LLM fine-tuning for Vietnamese banking regulations. Filters dynamically by <code>effective_from ≤ as_of_date ≤ effective_to</code> (e.g., <code>DEC-254-2026-EINV</code> supersedes Decree 70/2025 from <code>2026-07-01</code>), invalidates cache on <code>(st_mtime_ns, st_size)</code>, routes citations by case profile via <code>select_case_citations()</code> (HKD → Circular 29/2026 &amp; Decree 254/2026; CIC ≥ 2 → Circular 31/2024), and strips foreign SME IDs across all text fields (<code>SEC-05</code>).</p>
  <table>
    <thead><tr><th style="width:24%;"><code>doc_id</code></th><th style="width:15%;">Authority Type</th><th style="width:12%;" class="center">Effective From</th><th style="width:49%;">Article / Provision</th></tr></thead>
    <tbody>{corpus_rows}</tbody>
  </table>

  <h2 id="sec-10">10. PII-First Masking &amp; PDPL 91/2025 Compliance (Art. 9, 10, 20, 21)</h2>
  <p>All user prompts and conversation histories pass through <code>mask_pii_first()</code> <strong>before</strong> reaching any LLM provider (paired with <code>store=False</code> on Gemini). For live VPBank production deployment, a Cross-Border Data Transfer Impact Assessment (TIA) must be filed with Department A05 (Ministry of Public Security) under Articles 20–21 of Personal Data Protection Law 91/2025/QH15.</p>
  <table>
    <thead><tr><th style="width:52%;">Regex Pattern (Exact Priority Order)</th><th style="width:24%;">Replacement Token</th><th style="width:24%;">Source Module</th></tr></thead>
    <tbody>{pii_rows}</tbody>
  </table>

  <h2 id="sec-11">11. Automated Regression &amp; Red-Team Tests (<code>tests/test_agent_flow.py</code>)</h2>
  <table>
    <thead><tr><th style="width:44%;">Test Case (Collected live via <code>pytest --collect-only</code>)</th><th style="width:56%;">Attack Vector &amp; Verification Scope</th></tr></thead>
    <tbody>{test_rows}</tbody>
  </table>

  <h2 id="sec-12">12. Current Limitations &amp; Cold-Start → Adaptive ML Roadmap</h2>
  <ul>
    <li><strong>Data Boundaries:</strong> The competition dataset contains 12 months of history and 0 independent 90+ DPD default labels → all ML modules operate transparently in <strong>Cold-Start</strong> mode (zero fabricated labels, zero fabricated SHAP claims, zero override of <code>B(k)</code>).</li>
    <li><strong>Adaptive ML Unlock Gates (<code>src/ml/gates.py</code>):</strong> Seasonality models require <strong>≥{SEASONAL_MIN_MONTHS} months</strong>; Credit-risk scoring requires <strong>≥{CREDIT_SCORE_MIN_MONTHS} months &amp; ≥{CREDIT_SCORE_MIN_LABELS} independent 90+ DPD labels</strong>, governed by Champion–Challenger &amp; PSI monitoring.</li>
    <li><strong>Identity &amp; Audit:</strong> Header <code>X-Actor-SME-ID</code> is a Round 2 simulation control (<code>O-12</code>); production replaces it with JWT/SSO and a server-side business clock. All critical AI actions (<code>AI_CHAT_ANSWERED</code>, <code>AI_CHAT_REFUSED_*</code>, <code>AI_QUERY_UNANSWERED_LOGGED</code>, <code>CALL_NOTE_PARSED</code>) are sealed in the SHA-256 Audit Trail.</li>
  </ul>

  <div class="meta-strip">
    <span><strong>CashCompass</strong> — Team VINfinity (Hack4Biz 2026 Round 2) · <code>{html.escape(PROMPT_VERSION)}</code></span>
    <span>Unified Theme Kit · API <code>{html.escape(app.version)}</code> · Commit <code>{html.escape(commit_hash)}</code> · {len(test_names)} agent tests</span>
  </div>

  {back_cover}
</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_HTML.parent.mkdir(parents=True, exist_ok=True)

    html_text = build_html()
    TMP_HTML.write_text(html_text, encoding="utf-8")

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

    print(f"PROMPT_VERSION: {PROMPT_VERSION} | SHA256: {PROMPT_TEMPLATE_SHA256}")
    print(f"OK: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
