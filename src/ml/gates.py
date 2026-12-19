"""Data Sufficiency & Champion-Challenger Gates for D-13 Cold-Start -> Adaptive ML.

Compliant with BRD v2.9 §9.3C:
- No ML model may silently replace a transparent baseline without sufficient history
  and independent observed outcome labels.
- Provides typed Protocols so Phase 2 Adaptive ML models can plug in cleanly.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Literal, Protocol

SEASONAL_MIN_MONTHS = 24
CREDIT_SCORE_MIN_MONTHS = 18
CREDIT_SCORE_MIN_LABELS = 500


@dataclass(frozen=True)
class GateDecision:
    mode: Literal["cold_start", "adaptive_ml"]
    history_months: int
    required_months: int
    independent_labels: int
    required_labels: int
    reason_vi: str


def evaluate_seasonal_gate(history_months: int) -> GateDecision:
    """Block rolling-origin ML seasonality until ≥24 months (2 full annual cycles)."""
    months = max(0, int(history_months))
    if months >= SEASONAL_MIN_MONTHS:
        return GateDecision(
            mode="adaptive_ml",
            history_months=months,
            required_months=SEASONAL_MIN_MONTHS,
            independent_labels=0,
            required_labels=0,
            reason_vi=(
                f"Đủ {months} tháng dữ liệu (≥{SEASONAL_MIN_MONTHS} tháng): "
                "mở khóa chế độ Adaptive ML mùa vụ (cần thắng baseline out-of-time)."
            ),
        )
    return GateDecision(
        mode="cold_start",
        history_months=months,
        required_months=SEASONAL_MIN_MONTHS,
        independent_labels=0,
        required_labels=0,
        reason_vi=(
            f"Chỉ có {months} tháng lịch sử (<{SEASONAL_MIN_MONTHS} tháng): "
            "giữ chế độ Cold-Start (thống kê thực nghiệm + Preset What-If, không ghi đè B(k))."
        ),
    )


def evaluate_credit_score_gate(
    history_months: int,
    independent_default_labels: int,
) -> GateDecision:
    """Block supervised PD/LightGBM until ≥18 months and ≥500 independent 90+ DPD labels."""
    months = max(0, int(history_months))
    labels = max(0, int(independent_default_labels))
    if months >= CREDIT_SCORE_MIN_MONTHS and labels >= CREDIT_SCORE_MIN_LABELS:
        return GateDecision(
            mode="adaptive_ml",
            history_months=months,
            required_months=CREDIT_SCORE_MIN_MONTHS,
            independent_labels=labels,
            required_labels=CREDIT_SCORE_MIN_LABELS,
            reason_vi=(
                f"Đủ {months} tháng và {labels} nhãn vỡ nợ 90+ DPD độc lập: "
                "mở khóa chế độ Adaptive LightGBM (cần calibration, reject inference & kiểm soát PSI)."
            ),
        )
    return GateDecision(
        mode="cold_start",
        history_months=months,
        required_months=CREDIT_SCORE_MIN_MONTHS,
        independent_labels=labels,
        required_labels=CREDIT_SCORE_MIN_LABELS,
        reason_vi=(
            f"Chưa đủ điều kiện học có giám sát ({months}/{CREDIT_SCORE_MIN_MONTHS} tháng, "
            f"{labels}/{CREDIT_SCORE_MIN_LABELS} nhãn 90+ DPD độc lập): giữ Thẻ điểm sức khỏe "
            "dòng tiền minh bạch 0–100 (không bịa nhãn từ engine, không quy ra PD)."
        ),
    )


def evaluate_champion_challenger(
    baseline_error: float,
    challenger_error: float,
    *,
    psi: float = 0.0,
    min_relative_gain: float = 0.05,
    max_psi: float = 0.25,
) -> tuple[bool, str]:
    """Phase 2 promotion & drift rollback gate (must beat simple baseline & stay within PSI)."""
    if not (
        math.isfinite(baseline_error)
        and math.isfinite(challenger_error)
        and math.isfinite(psi)
        and baseline_error > 0.0
        and challenger_error >= 0.0
        and psi >= 0.0
    ):
        return False, "Keep baseline: chỉ số lỗi/PSI không hợp lệ (âm hoặc không hữu hạn)."
    if psi > max_psi:
        return False, f"Rollback: PSI={psi:.3f} vượt ngưỡng ổn định {max_psi:.2f}."
    rel_gain = (baseline_error - challenger_error) / baseline_error
    if rel_gain >= min_relative_gain:
        return True, f"Promote: Challenger giảm sai số {rel_gain * 100:.1f}% (PSI={psi:.3f})."
    return (
        False,
        f"Keep baseline: mức cải thiện {rel_gain * 100:.1f}% thấp hơn ngưỡng {min_relative_gain * 100:.1f}%.",
    )


class SeasonalForecasterProtocol(Protocol):
    """Plug-in interface for Phase 2 Adaptive rolling-origin seasonal forecaster."""

    def fit(self, monthly_history: list[dict[str, Any]]) -> None: ...

    def predict_shock_pct(self, sme_context: dict[str, Any]) -> dict[str, Any]: ...


class CreditRiskScorerProtocol(Protocol):
    """Plug-in interface for Phase 2 Adaptive supervised credit risk scorer (90+ DPD)."""

    def fit(self, features: list[dict[str, Any]], labels_90dpd: list[int]) -> None: ...

    def score_case(self, sme_features: dict[str, Any]) -> dict[str, Any]: ...
