"""Tests for Day 4 D-13 Cold-Start -> Adaptive ML Layer (§9.3C compliance & P0 invariance)."""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.state import evaluate_case_core, store
from src.core.data_loader import DEMO_ORDER, load_case_bundle, sqlite_available
from src.ml.anomaly_screener import compute_anomaly_signal
from src.ml.cashflow_health import compute_cashflow_health_signal
from src.ml.gates import (
    evaluate_champion_challenger,
    evaluate_credit_score_gate,
    evaluate_seasonal_gate,
)
from src.ml.pipeline import compute_ml_signals
from src.ml.seasonal_profile import compute_seasonal_signal


@pytest.fixture(autouse=True)
def _reset_store() -> None:
    store.reset()


client = TestClient(app)


def test_d13_data_sufficiency_and_champion_challenger_gates() -> None:
    assert evaluate_seasonal_gate(12).mode == "cold_start"
    assert evaluate_seasonal_gate(23).mode == "cold_start"
    assert evaluate_seasonal_gate(24).mode == "adaptive_ml"

    assert evaluate_credit_score_gate(12, 0).mode == "cold_start"
    assert evaluate_credit_score_gate(24, 200).mode == "cold_start"
    assert evaluate_credit_score_gate(18, 500).mode == "adaptive_ml"

    promote, _ = evaluate_champion_challenger(0.20, 0.17, psi=0.10)
    assert promote is True
    keep, _ = evaluate_champion_challenger(0.20, 0.195, psi=0.05)
    assert keep is False
    rollback, msg = evaluate_champion_challenger(0.20, 0.10, psi=0.35)
    assert rollback is False
    assert "Rollback" in msg
    nan_ok, _ = evaluate_champion_challenger(float("nan"), 0.10, psi=0.05)
    assert nan_ok is False
    neg_ok, _ = evaluate_champion_challenger(0.20, -0.01, psi=0.05)
    assert neg_ok is False


def test_seasonal_profile_empirical_and_historical_only() -> None:
    ev = evaluate_case_core("SME0009", with_cfar=False)
    before_bal = [pt["so_du_cuoi_vnd"] for pt in ev["cf"]["points"]]

    # ML-02: strictly historical — works identically without 26w forecast `cf`
    sig, hist_months = compute_seasonal_signal(ev["case"], None)
    after_bal = [pt["so_du_cuoi_vnd"] for pt in ev["cf"]["points"]]

    assert hist_months == 12
    assert sig.status == "cold_start"
    assert sig.hidden_gap_detected is False
    assert sig.hidden_gap_weeks == []
    assert sig.peak_to_trough_drop_pct < 0.0
    assert sig.recommended_what_if_shock_pct == sig.peak_to_trough_drop_pct
    assert (sig.industry_sample_size or 0) > 0
    assert before_bal == after_bal  # P0: never mutates B(k)


def test_cashflow_health_scorecard_transparent_and_sensitivity() -> None:
    ev = evaluate_case_core("SME1338", with_cfar=False)
    sig = compute_cashflow_health_signal("SME1338", ev["case"], ev["wc"])

    assert sig.status == "cold_start"
    assert sig.uses_cic_or_bctc is False
    assert sig.top_shap_factors == []
    assert sig.cashflow_health_score is not None
    assert 0.0 <= sig.cashflow_health_score <= 100.0
    assert len(sig.score_breakdown) == 4
    pts_sum = round(sum(item["points"] for item in sig.score_breakdown), 1)
    assert abs(pts_sum - sig.cashflow_health_score) <= 0.2
    assert sig.sensitivity_max_delta is not None
    assert 0.0 <= sig.sensitivity_max_delta <= 25.0


@pytest.mark.skipif(not sqlite_available(), reason="SQLite dataset required for full anomaly test")
def test_anomaly_screener_both_methods_past_only_and_red_line_3() -> None:
    for method in ("robust_mad", "isolation_forest"):
        # SME1206 has highest relative owner withdrawal (25.94% annual / 3.11x monthly rev)
        high_w = compute_anomaly_signal("SME1206", method=method)
        assert high_w.status == "cold_start"
        assert high_w.method == method
        assert high_w.is_anomaly is True
        assert any("rút vốn chủ" in f.lower() for f in high_w.flags)
        assert "không phải kết luận gian lận" in high_w.non_accusatory_disclaimer_vi
        # Red Line #4: zero foreign SME IDs inside target SME's explanation flags
        for flag in high_w.flags:
            assert "SME0311" not in flag and "SME1187" not in flag and "SME0802" not in flag

        # SME1313 has extreme historical interest-to-revenue (43.77%)
        high_int = compute_anomaly_signal("SME1313", method=method)
        assert high_int.is_anomaly is True
        assert any("lãi vay" in f.lower() for f in high_int.flags)

        # Warm-cache latency check (< 50ms per case)
        t0 = time.perf_counter()
        for sid in DEMO_ORDER:
            compute_anomaly_signal(sid, method=method)
        avg_ms = (time.perf_counter() - t0) * 1000.0 / len(DEMO_ORDER)
        assert avg_ms < 50.0

    # ML-03: unknown SME returns honest unavailable/null signal (not reassuring 0.0)
    missing = compute_anomaly_signal("SME9999", method="robust_mad")
    assert missing.status == "not_deployed"
    assert missing.is_anomaly is None
    assert missing.anomaly_score is None


def test_p0_deterministic_invariance_with_ml_signals_active() -> None:
    for sid in DEMO_ORDER:
        ev_before = evaluate_case_core(sid, with_cfar=False)
        bundle = load_case_bundle(sid)
        before_gap = (
            ev_before["cf"]["need_with_buffer_26w_vnd"],
            ev_before["cf"]["min_26w_bal_vnd"],
            ev_before["cf"]["min_26w_week"],
            ev_before["dec_res"]["decision"].recommendation_type.value,
            ev_before["dec_res"]["decision"].r19b_flag,
        )
        # Warm cache & run full D-13 ML pipeline
        t0 = time.perf_counter()
        ml = compute_ml_signals(sid, bundle, ev_before["cf"], ev_before["wc"])
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert ml.model_status == "cold_start_baseline"
        assert ml.lifecycle_mode == "cold_start"
        assert elapsed_ms < 2500.0  # first call may warm SQLite cache

        ev_after = evaluate_case_core(sid, with_cfar=False)
        after_gap = (
            ev_after["cf"]["need_with_buffer_26w_vnd"],
            ev_after["cf"]["min_26w_bal_vnd"],
            ev_after["cf"]["min_26w_week"],
            ev_after["dec_res"]["decision"].recommendation_type.value,
            ev_after["dec_res"]["decision"].r19b_flag,
        )
        assert before_gap == after_gap

        # Warm inference check
        t1 = time.perf_counter()
        compute_ml_signals(sid, bundle, ev_before["cf"], ev_before["wc"])
        assert (time.perf_counter() - t1) * 1000.0 < 50.0

        # API /analyze exposes new D-13 fields cleanly
        api_res = client.get(f"/api/v1/cases/{sid}/analyze", params={"role": "rm"})
        assert api_res.status_code == 200
        ml_json = api_res.json()["ml_signals"]
        assert ml_json["model_status"] == "cold_start_baseline"
        assert ml_json["alt_credit_risk"]["top_shap_factors"] == []
        assert ml_json["seasonal_overlay"]["recommended_what_if_shock_pct"] is not None
