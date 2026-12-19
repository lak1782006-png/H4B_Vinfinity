"""Unified D-13 Cold-Start -> Adaptive ML Lifecycle Pipeline (BRD v2.9 §9.3C).

Guaranteed P0 Invariance:
- Reading or toggling this module NEVER mutates deterministic `B(k)`, `gap_metrics`,
  eligibility rules, `R-18`, `R-19`, or `R-19b`.
"""

from __future__ import annotations

import os
from typing import Any

from backend.schemas import MLSignals
from src.core.params import REFERENCE_DATE_DEFAULT
from src.ml.anomaly_screener import AnomalyMethod, compute_anomaly_signal
from src.ml.cashflow_health import compute_cashflow_health_signal
from src.ml.gates import evaluate_credit_score_gate, evaluate_seasonal_gate
from src.ml.seasonal_profile import compute_seasonal_signal


def _resolve_anomaly_method(override: str | None) -> AnomalyMethod:
    raw = (override or os.getenv("CASHCOMPASS_ANOMALY_METHOD", "robust_mad")).strip().lower()
    if raw == "isolation_forest":
        return "isolation_forest"
    return "robust_mad"


def compute_ml_signals(
    sme_id: str,
    bundle: dict[str, Any],
    cf: dict[str, Any],
    wc: dict[str, Any],
    *,
    anomaly_method: str | None = None,
) -> MLSignals:
    """Compute all three D-13 Cold-Start signals in < 50ms per case (after cache warmup)."""
    case = bundle.get("case", {})
    seasonal_signal, history_months = compute_seasonal_signal(case, cf)
    health_signal = compute_cashflow_health_signal(sme_id, case, wc)

    method = _resolve_anomaly_method(anomaly_method)
    ref_date = str(case.get("reference_date") or REFERENCE_DATE_DEFAULT)
    anomaly_signal = compute_anomaly_signal(sme_id, method=method, as_of_date=ref_date)

    seasonal_gate = evaluate_seasonal_gate(history_months)
    credit_gate = evaluate_credit_score_gate(
        history_months=history_months,
        independent_default_labels=0,
    )

    gate_reason = f"{seasonal_gate.reason_vi} | {credit_gate.reason_vi}"
    return MLSignals(
        model_status="cold_start_baseline",
        lifecycle_mode="cold_start",
        gate_reason_vi=gate_reason,
        seasonal_overlay=seasonal_signal,
        alt_credit_risk=health_signal,
        anomaly_detector=anomaly_signal,
    )
