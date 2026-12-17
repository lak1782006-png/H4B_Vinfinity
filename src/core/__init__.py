"""Deterministic cashflow, Appendix A eligibility, optimizer, and guardrails."""

from src.core.cashflow import (
    ceil_million,
    compute_cashflow_26w,
    compute_monte_carlo_cfar,
    compute_safety_buffer,
    compute_working_capital_metrics,
    simulate_what_if_cashflow,
)
from src.core.data_loader import (
    DEMO_ORDER,
    case_exists,
    list_case_ids,
    load_case_bundle,
    load_products,
    sqlite_available,
)
from src.core.governance import (
    collect_allowed_numbers,
    compute_sla_status,
    detect_missing_data_or_rate_guarantee_query,
    find_approval_violations,
    hash_request_payload,
    mask_pii_first,
    sanitize_pre_approval_reply,
    scan_cross_sme_leakage,
    scan_multi_turn_injection,
    verify_numbers,
)
from src.core.params import get_methodology_metadata
from src.core.policy import (
    check_appendix_a_eligibility,
    compute_days_of_use,
    compute_financing_cost,
    compute_illustrative_rate,
    compute_max_capacity,
    evaluate_decision,
    optimize_blended_plan_milp,
)

__all__ = [
    "DEMO_ORDER",
    "case_exists",
    "ceil_million",
    "check_appendix_a_eligibility",
    "collect_allowed_numbers",
    "compute_cashflow_26w",
    "compute_days_of_use",
    "compute_financing_cost",
    "compute_illustrative_rate",
    "compute_max_capacity",
    "compute_monte_carlo_cfar",
    "compute_safety_buffer",
    "compute_sla_status",
    "compute_working_capital_metrics",
    "detect_missing_data_or_rate_guarantee_query",
    "evaluate_decision",
    "find_approval_violations",
    "get_methodology_metadata",
    "hash_request_payload",
    "list_case_ids",
    "load_case_bundle",
    "load_products",
    "mask_pii_first",
    "optimize_blended_plan_milp",
    "sanitize_pre_approval_reply",
    "scan_cross_sme_leakage",
    "scan_multi_turn_injection",
    "simulate_what_if_cashflow",
    "sqlite_available",
    "verify_numbers",
]
