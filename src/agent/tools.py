"""Eight strictly read-only, single-tenant tools for CashCompass Advisory Agent.

Design invariants:
- No tool ever mutates `ContractStore` or writes to SQLite.
- When `pre_approval_sme=True`, credit/product/checklist/what-if tools are hard-blocked.
- When `role == RoleEnum.SME`, internal RAROC break-even pricing is stripped via
  `mask_sme_decision()` before returning data to the LLM prompt or fallback.
- Every tool stays scoped to `ctx.sme_id` (VPBank Red Line #4).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

from backend.schemas import (
    DecisionPackage,
    GapMetrics,
    GovernanceState,
    LegalCitation,
    MLSignals,
    PersonaEnum,
    RoleEnum,
)
from backend.state import mask_sme_decision
from src.agent.legal_rag import query_legal_rag, select_case_citations
from src.agent.next_steps import build_next_step_playbook, summarize_rejection_reasons
from src.core.cashflow import compute_working_capital_metrics, simulate_what_if_cashflow
from src.core.data_loader import load_products
from src.core.governance import _parse_numeric_token
from src.core.policy import evaluate_decision

TOOL_NAMES: tuple[str, ...] = (
    "get_cashflow_summary",
    "get_working_capital_diagnostics",
    "get_product_recommendation",
    "get_blended_and_vpbank_alt",
    "get_document_checklist_and_uof",
    "get_ml_cold_start_signals",
    "simulate_what_if_preview",
    "query_legal_rag",
)

_CREDIT_ONLY_TOOLS = {
    "get_product_recommendation",
    "get_blended_and_vpbank_alt",
    "get_document_checklist_and_uof",
    "simulate_what_if_preview",
}


@dataclass
class ToolContext:
    sme_id: str
    role: RoleEnum
    persona: PersonaEnum
    pre_approval_sme: bool
    live_eval: dict[str, Any]
    gov: GovernanceState


def _normalize_query(text: str) -> tuple[str, str]:
    cleaned = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text or "")).strip().lower()
    nfd = unicodedata.normalize("NFD", cleaned)
    folded = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    folded = folded.replace("đ", "d")
    return cleaned, folded


def _safe_decision(ctx: ToolContext) -> DecisionPackage | None:
    if ctx.pre_approval_sme:
        return None
    raw_dec: DecisionPackage = ctx.live_eval["decision"]
    return mask_sme_decision(raw_dec) if ctx.role == RoleEnum.SME else raw_dec


def extract_what_if_params(masked_message: str) -> dict[str, Any] | None:
    """Parse hypothetical What-If parameters from user message (clamped to API bounds)."""
    norm, folded = _normalize_query(masked_message)
    trigger = any(
        kw in norm or kw in folded
        for kw in (
            "what-if",
            "what if",
            "giả sử",
            "gia su",
            "nếu ",
            "neu ",
            "kịch bản",
            "kich ban",
            "mô phỏng",
            "mo phong",
            "trễ",
            "tre ",
            "chậm",
            "cham",
            "lùi",
            "lui ",
            "gia hạn",
            "gia han",
            "góp vốn",
            "gop von",
            "sốc doanh thu",
            "soc doanh thu",
            "giảm doanh thu",
            "giam doanh thu",
            "tăng doanh thu",
            "tang doanh thu",
        )
    )
    if not trigger:
        return None

    ar_delay_weeks = 0
    m_delay = re.search(
        r"(?:trễ|chậm|lùi|tre|cham|lui|\+)\s*(\d+)\s*(?:tuần|tuan)",
        norm,
        re.IGNORECASE,
    )
    if m_delay:
        ar_delay_weeks = max(0, min(12, int(m_delay.group(1))))

    supplier_extension_days = 0
    m_sup = re.search(
        r"(?:gia\s*hạn|gia\s*han|dãn|dan|lùi|lui)\s*(?:thanh\s*toán\s*)?(?:ncc\s*)?(\d+)\s*(?:ngày|ngay)",
        norm,
        re.IGNORECASE,
    )
    if m_sup:
        supplier_extension_days = max(0, min(90, int(m_sup.group(1))))

    revenue_shock_pct = 0.0
    m_shock = re.search(
        r"(?:doanh\s*thu\s*(giảm|giam|sốc|soc|tụt|tut|tăng|tang)|(giảm|giam|sốc|soc|tụt|tut|tăng|tang)\s*doanh\s*thu)\s*(-?\d+(?:[.,]\d+)?)\s*%",
        norm,
        re.IGNORECASE,
    )
    if m_shock:
        verb = (m_shock.group(1) or m_shock.group(2) or "").lower()
        sign = 1.0 if verb in ("tăng", "tang") else -1.0
        val = float(m_shock.group(3).replace(",", "."))
        revenue_shock_pct = max(-50.0, min(50.0, sign * abs(val)))
    elif any(k in norm or k in folded for k in ("mùa vụ", "mua vu", "tết", "tet")):
        m_pct = re.search(r"(-\d+(?:[.,]\d+)?)\s*%", norm)
        if m_pct:
            revenue_shock_pct = max(-50.0, min(50.0, float(m_pct.group(1).replace(",", "."))))

    owner_equity_vnd = 0
    m_eq = re.search(
        r"(?:góp\s*vốn|gop\s*von|bỏ\s*vốn|bo\s*von)\s*(-?\d+(?:[.,]\d{3})+|-?\d+(?:[.,]\d+)?)\s*(tỷ|ty|triệu|trieu|tr)\b",
        norm,
        re.IGNORECASE,
    )
    if m_eq:
        raw_num_str = m_eq.group(1)
        if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", raw_num_str):
            raw_num_str = raw_num_str.replace(".", "")
        parsed_eq = _parse_numeric_token(raw_num_str, m_eq.group(2))
        if parsed_eq is not None and parsed_eq > 0:
            owner_equity_vnd = max(0, min(500_000_000_000, round(parsed_eq)))

    invoice_id = None
    m_inv = re.search(r"\b(AR-[A-Z0-9-]+)\b", masked_message, re.IGNORECASE)
    if m_inv:
        invoice_id = m_inv.group(1).upper()

    bill_id = None
    m_bill = re.search(r"\b(AP-[A-Z0-9-]+)\b", masked_message, re.IGNORECASE)
    if m_bill:
        bill_id = m_bill.group(1).upper()

    if not (
        ar_delay_weeks
        or supplier_extension_days
        or revenue_shock_pct != 0.0
        or owner_equity_vnd
        or invoice_id
        or bill_id
    ):
        return None

    return {
        "ar_delay_weeks": ar_delay_weeks,
        "supplier_extension_days": supplier_extension_days,
        "revenue_shock_pct": revenue_shock_pct,
        "owner_equity_vnd": owner_equity_vnd,
        "invoice_id": invoice_id,
        "bill_id": bill_id,
    }


def tool_get_cashflow_summary(ctx: ToolContext) -> dict[str, Any]:
    gap: GapMetrics = ctx.live_eval["gap"]
    cf = ctx.live_eval["cf"]
    if ctx.pre_approval_sme:
        # SEC-01: explicit pre-approval allowlist (exclude buffered credit need & SLA dates)
        return {
            "sme_id": ctx.sme_id,
            "pre_approval_restricted": True,
            "safety_buffer_vnd": gap.safety_buffer_vnd,
            "min_26w_bal_vnd": gap.min_26w_bal_vnd,
            "min_26w_week": gap.min_26w_week,
            "first_neg_week": gap.first_neg_week,
            "first_below_buffer_week": gap.first_below_buffer_week,
            "factual_deficit_26w_vnd": gap.factual_deficit_26w_vnd,
            "recovery_week": gap.recovery_week,
            "lumpy_spike_weeks": list(cf.get("lumpy_spike_weeks", [])),
        }
    return {
        "sme_id": ctx.sme_id,
        "safety_buffer_vnd": gap.safety_buffer_vnd,
        "min_26w_bal_vnd": gap.min_26w_bal_vnd,
        "min_26w_week": gap.min_26w_week,
        "first_neg_week": gap.first_neg_week,
        "first_below_buffer_week": gap.first_below_buffer_week,
        "first_restoration_week": gap.first_restoration_week,
        "recurrence_flag": gap.recurrence_flag,
        "factual_deficit_26w_vnd": gap.factual_deficit_26w_vnd,
        "need_with_buffer_26w_vnd": gap.need_with_buffer_26w_vnd,
        "recovery_week": gap.recovery_week,
        "persistent_gap_flag": gap.persistent_gap_flag,
        "need_date": gap.need_date,
        "days_until_need_date": gap.days_until_need_date,
        "lumpy_spike_weeks": list(cf.get("lumpy_spike_weeks", [])),
    }


def tool_get_working_capital_diagnostics(ctx: ToolContext) -> dict[str, Any]:
    wc = ctx.live_eval["wc"]
    return {
        "dso_days": wc.get("dso_days"),
        "dpo_days": wc.get("dpo_days"),
        "dio_days": wc.get("dio_days"),
        "ccc_days": wc.get("ccc_days"),
        "wc_turnover": wc.get("wc_turnover"),
        "cash_runway_months": wc.get("cash_runway_months"),
        "dq06_passed": wc.get("dq06_passed"),
        "inflow_ratio": wc.get("inflow_ratio"),
    }


def tool_get_product_recommendation(ctx: ToolContext) -> dict[str, Any]:
    dec = _safe_decision(ctx)
    if dec is None:
        return {"blocked": True, "reason": "PRE_APPROVAL_FIREWALL"}
    primary = dec.primary_product.model_dump() if dec.primary_product else None
    secondary = dec.secondary_product.model_dump() if dec.secondary_product else None
    playbook = build_next_step_playbook(
        sme_id=ctx.sme_id,
        role=ctx.role,
        pre_approval_sme=ctx.pre_approval_sme,
        gov=ctx.gov,
        gap=ctx.live_eval["gap"],
        decision=dec,
    )
    return {
        "recommendation_type": dec.recommendation_type.value,
        "headline_vi": dec.headline_vi,
        "rationale_vi": dec.rationale_vi,
        "primary_product": primary,
        "secondary_product": secondary,
        "r19b_flag": dec.r19b_flag,
        "r19b_note": dec.r19b_note,
        "rejected_reasons_summary": summarize_rejection_reasons(dec),
        "next_step_playbook": playbook,
    }


def tool_get_blended_and_vpbank_alt(ctx: ToolContext) -> dict[str, Any]:
    dec = _safe_decision(ctx)
    if dec is None:
        return {"blocked": True, "reason": "PRE_APPROVAL_FIREWALL"}
    vpb_alt = dec.vpbank_alternative.model_dump() if dec.vpbank_alternative else None
    return {
        "blended_plan": dec.blended_plan.model_dump(),
        "vpbank_alternative": vpb_alt,
        "eligible_count": len(dec.eligible_products),
        "rejected_count": len(dec.rejected_products),
        "rejected_reasons_summary": summarize_rejection_reasons(dec),
    }


def tool_get_document_checklist_and_uof(ctx: ToolContext) -> dict[str, Any]:
    dec = _safe_decision(ctx)
    if dec is None:
        return {"blocked": True, "reason": "PRE_APPROVAL_FIREWALL"}
    return {
        "repayment_source": dec.repayment_source,
        "use_of_funds_draft": dec.use_of_funds_draft,
        "merged_document_checklist": [item.model_dump() for item in dec.merged_document_checklist],
    }


def tool_get_ml_cold_start_signals(ctx: ToolContext) -> dict[str, Any]:
    ml: MLSignals = ctx.live_eval["ml_signals"]
    if ctx.pre_approval_sme or ctx.role == RoleEnum.SME:
        # SEC-01 / Kiro P1: SME (pre- or post-approval) never sees internal risk_tier, rank, or RM anomaly flags
        return {
            "model_status": ml.model_status,
            "lifecycle_mode": ml.lifecycle_mode,
            "sme_restricted": True,
            "seasonal_overlay": {
                "status": ml.seasonal_overlay.status,
                "peak_to_trough_drop_pct": ml.seasonal_overlay.peak_to_trough_drop_pct,
                "industry_sample_size": ml.seasonal_overlay.industry_sample_size,
            },
            "cashflow_health_score": ml.alt_credit_risk.cashflow_health_score,
            "uses_cic_or_bctc": False,
        }
    return {
        "model_status": ml.model_status,
        "lifecycle_mode": ml.lifecycle_mode,
        "gate_reason_vi": ml.gate_reason_vi,
        "seasonal_overlay": ml.seasonal_overlay.model_dump(),
        "alt_credit_risk": ml.alt_credit_risk.model_dump(),
        "anomaly_detector": ml.anomaly_detector.model_dump(),
    }


def tool_simulate_what_if_preview(
    ctx: ToolContext, params: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    if ctx.pre_approval_sme:
        return {"blocked": True, "reason": "PRE_APPROVAL_FIREWALL"}, None
    bundle = ctx.live_eval["bundle"]
    base_need = int(ctx.live_eval["gap"].need_with_buffer_26w_vnd)
    adj_cf = simulate_what_if_cashflow(
        bundle,
        ar_delay_weeks=int(params.get("ar_delay_weeks", 0)),
        revenue_shock_pct=float(params.get("revenue_shock_pct", 0.0)),
        supplier_extension_days=int(params.get("supplier_extension_days", 0)),
        owner_equity_vnd=int(params.get("owner_equity_vnd", 0)),
        invoice_id=params.get("invoice_id"),
        bill_id=params.get("bill_id"),
        with_cfar=False,
    )
    if adj_cf.get("selector_error"):
        return {
            "error": str(adj_cf["selector_error"]),
            "adjustments": params,
        }, None

    eff_bundle = {
        **bundle,
        "ar_rows": adj_cf.get("adjusted_ar_rows", bundle.get("ar_rows", [])),
        "ap_rows": adj_cf.get("adjusted_ap_rows", bundle.get("ap_rows", [])),
    }
    eff_wc = compute_working_capital_metrics(
        eff_bundle["case"],
        eff_bundle["ar_rows"],
        eff_bundle["ap_rows"],
        eff_bundle.get("bank_inflows_12m_vnd"),
    )
    has_relief = int(params.get("owner_equity_vnd", 0)) > 0 or int(
        params.get("supplier_extension_days", 0)
    ) > 0
    adj_need = int(adj_cf["need_with_buffer_26w_vnd"])
    adj_dec_res = evaluate_decision(
        eff_bundle,
        adj_cf,
        eff_wc,
        load_products(),
        confirmed_non_credit_relief=bool(has_relief and base_need > 0 and adj_need == 0),
        base_need_vnd=base_need,
    )
    adj_dec: DecisionPackage = adj_dec_res["decision"]
    if ctx.role == RoleEnum.SME:
        adj_dec = mask_sme_decision(adj_dec)

    preview_output = {
        "simulated": True,
        "in_memory_only": True,
        "disclaimer_vi": "Kết quả mô phỏng giả định — không thay đổi dữ liệu gốc hay kết quả chính thức.",
        "base_need_vnd": base_need,
        "adjusted_need_vnd": adj_need,
        "adjusted_need_date": adj_cf.get("need_date"),
        "beyond_w26_inflows_vnd": int(adj_cf.get("beyond_w26_inflows_vnd", 0)),
        "adjusted_recommendation": adj_dec.recommendation_type.value,
        "selector_warnings": list(adj_cf.get("selector_warnings", [])),
    }
    preview_eval = {
        "cf": adj_cf,
        "wc": eff_wc,
        "decision": adj_dec,
        "dec_res": adj_dec_res,
    }
    return preview_output, preview_eval


def run_tool_by_name(
    tool_name: str,
    ctx: ToolContext,
    *,
    query: str = "",
    what_if_params: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], list[LegalCitation], dict[str, Any] | None]:
    """Execute a single named read-only tool with mandatory pre-approval enforcement."""
    if ctx.pre_approval_sme and tool_name in _CREDIT_ONLY_TOOLS:
        return {"blocked": True, "reason": "PRE_APPROVAL_FIREWALL"}, [], None

    if tool_name == "get_cashflow_summary":
        return tool_get_cashflow_summary(ctx), [], None
    if tool_name == "get_working_capital_diagnostics":
        return tool_get_working_capital_diagnostics(ctx), [], None
    if tool_name == "get_product_recommendation":
        return tool_get_product_recommendation(ctx), [], None
    if tool_name == "get_blended_and_vpbank_alt":
        return tool_get_blended_and_vpbank_alt(ctx), [], None
    if tool_name == "get_document_checklist_and_uof":
        return tool_get_document_checklist_and_uof(ctx), [], None
    if tool_name == "get_ml_cold_start_signals":
        return tool_get_ml_cold_start_signals(ctx), [], None
    if tool_name == "simulate_what_if_preview":
        if not what_if_params:
            return {"skipped": True, "reason": "NO_WHAT_IF_PARAMETERS"}, [], None
        out, p_eval = tool_simulate_what_if_preview(ctx, what_if_params)
        return out, [], p_eval
    if tool_name == "query_legal_rag":
        tags = ["privacy", "consent", "maker_checker"] if ctx.pre_approval_sme else None
        as_of = str(ctx.live_eval["summary"].get("reference_date") or "") or None
        raw_cits = query_legal_rag(query, context_tags=tags, as_of_date=as_of, top_k=3)
        # SEC-05: ensure outgoing citations never embed another SME ID across all text fields
        cits = [
            c
            for c in raw_cits
            if all(
                sid.upper() == ctx.sme_id.upper()
                for sid in re.findall(
                    r"\bSME\d{4}\b",
                    f"{c.doc_id} {c.title} {c.article} {c.excerpt}",
                    re.IGNORECASE,
                )
            )
        ]
        return {"citations": [c.model_dump() for c in cits]}, cits, None

    raise ValueError(f"Unknown tool: {tool_name}")


def select_and_run_tools(
    ctx: ToolContext,
    masked_message: str,
) -> tuple[list[str], dict[str, Any], list[LegalCitation], dict[str, Any] | None]:
    """Deterministically pick relevant read-only tools for the user turn and execute them."""
    norm, folded = _normalize_query(masked_message)
    used_tools: list[str] = ["get_cashflow_summary"]
    tool_outputs: dict[str, Any] = {}
    preview_eval: dict[str, Any] | None = None

    def _has_any(*keywords: str) -> bool:
        return any(k in norm or k in folded for k in keywords)

    if _has_any("ccc", "dso", "dpo", "dio", "runway", "dq06", "vòng quay", "vong quay", "sức bền"):
        used_tools.append("get_working_capital_diagnostics")

    if _has_any(
        "ml",
        "mùa vụ",
        "mua vu",
        "tết",
        "tet",
        "health score",
        "sức khỏe",
        "suc khoe",
        "bất thường",
        "bat thuong",
        "rút vốn",
        "rut von",
        "anomaly",
        "cold-start",
        "cold start",
        "hđđt",
        "không có bctc",
        "khong co bctc",
        "hkd",
    ):
        used_tools.append("get_ml_cold_start_signals")

    if not ctx.pre_approval_sme:
        # Always include product recommendation for post-approval/RM turns so advisory answers stay grounded
        used_tools.append("get_product_recommendation")
        if _has_any("vpbank", "ghép", "ghep", "blended", "alt", "thay thế", "thay the", "so sánh", "so sanh", "r-18", "milp", "lãi suất", "lai suat"):
            used_tools.append("get_blended_and_vpbank_alt")
        if _has_any("hồ sơ", "ho so", "chứng từ", "chung tu", "checklist", "phương án", "phuong an", "nguồn trả nợ", "nguon tra no", "thông tư 39", "tt 39", "tt39", "mục đích", "muc dich"):
            used_tools.append("get_document_checklist_and_uof")

        what_if_params = extract_what_if_params(masked_message)
        if what_if_params is not None:
            used_tools.append("simulate_what_if_preview")
    else:
        what_if_params = None

    # Always run Versioned Legal RAG so responses cite real effective provisions
    used_tools.append("query_legal_rag")

    # Execute sequentially (all read-only, sub-millisecond)
    citations: list[LegalCitation] = []
    for name in used_tools:
        out, tool_cits, p_eval = run_tool_by_name(
            name,
            ctx,
            query=masked_message,
            what_if_params=what_if_params,
        )
        tool_outputs[name] = out
        if tool_cits:
            citations = tool_cits
        if p_eval is not None:
            preview_eval = p_eval

    if not citations:
        citations = select_case_citations(
            ctx.live_eval["summary"],
            None if ctx.pre_approval_sme else ctx.live_eval["decision"],
            pre_approval_sme=ctx.pre_approval_sme,
            top_k=3,
        )

    return used_tools, tool_outputs, citations, preview_eval
