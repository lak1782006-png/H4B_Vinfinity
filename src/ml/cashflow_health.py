"""Block 3.2 (D-13): Transparent HKD / SME Cashflow Health Scorecard (Cold-Start).

Compliant with BRD v2.9 §9.3C and Tri-Agent D-12 audit (`ML-01`, `ML-04`):
- Opens SQLite read-only (`mode=ro`) with explicit `<= reference_date` cutoff for
  both `monthly_financials` and `bank_transactions`.
- Uses ONLY 4 transparent SoR indicators (ZERO CIC, ZERO BCTC, ZERO future 26w,
  ZERO engine outcome labels, ZERO fake SHAP).
- Uses unified feature policy for both portfolio ranking and individual scoring.
- References Decree 254/2026/NĐ-CP (replacing expired Decree 70/2025 on 2026-07-01).
"""

from __future__ import annotations

import math
import sqlite3
import threading
from typing import Any

from backend.schemas import AltCreditRiskSignal
from src.core.data_loader import DB_PATH
from src.core.params import REFERENCE_DATE_DEFAULT

_BASE_WEIGHTS: dict[str, float] = {
    "cash_runway": 35.0,
    "dq06_bank_alignment": 30.0,
    "e_invoice_transparency": 20.0,
    "past_cashflow_stability": 15.0,
}

_CACHE_LOCK = threading.RLock()
_PORTFOLIO_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


def _open_readonly_sqlite() -> sqlite3.Connection:
    uri = f"{DB_PATH.resolve().as_uri()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _calc_rev_cv(revenues: list[float]) -> float | None:
    vals = [v for v in revenues if v >= 0.0]
    if len(vals) < 2:
        return None
    mean = sum(vals) / len(vals)
    if mean <= 0.0:
        return None
    var = sum((v - mean) ** 2 for v in vals) / len(vals)
    return math.sqrt(var) / mean


def _safe_int(val: Any) -> int:
    if val is None or val == "":
        return 0
    return int(float(val))


def _load_portfolio_health_cache(as_of_date: str) -> dict[str, Any]:
    """Load past-only 12m revenue CV and unbiased portfolio score distribution."""
    if not DB_PATH.exists():
        return {"rev_cv_by_sme": {}, "sorted_scores": []}

    cutoff_date = str(as_of_date or REFERENCE_DATE_DEFAULT).strip()
    cutoff_month = cutoff_date[:7] if len(cutoff_date) >= 7 else REFERENCE_DATE_DEFAULT[:7]
    stat = DB_PATH.stat()
    cache_key = (str(DB_PATH), stat.st_mtime_ns, stat.st_size, cutoff_date)

    with _CACHE_LOCK:
        if cache_key in _PORTFOLIO_CACHE:
            return _PORTFOLIO_CACHE[cache_key]

        conn = _open_readonly_sqlite()
        try:
            mf_rows = conn.execute(
                """
                SELECT sme_id, CAST(doanh_thu_vnd AS REAL) AS rev
                FROM monthly_financials
                WHERE thang <= ?
                ORDER BY sme_id ASC, thang ASC
                """,
                (cutoff_month,),
            ).fetchall()
            rev_series: dict[str, list[float]] = {}
            for sme_id, rev in mf_rows:
                rev_series.setdefault(str(sme_id), []).append(float(rev or 0.0))

            rev_cv_by_sme: dict[str, float] = {}
            for sme_id, revs in rev_series.items():
                cv = _calc_rev_cv(revs)
                if cv is not None:
                    rev_cv_by_sme[sme_id] = cv

            # ML-01: enforce strict transaction date cutoff
            inflow_map = {
                str(sid): float(tot or 0.0)
                for sid, tot in conn.execute(
                    """
                    SELECT sme_id, COALESCE(SUM(CAST(so_tien_vnd AS REAL)), 0.0)
                    FROM bank_transactions
                    WHERE huong = 'ghi_co' AND loai = 'thu_khach_hang' AND ngay <= ?
                    GROUP BY sme_id
                    """,
                    (cutoff_date,),
                ).fetchall()
            }
            # ML-04: unified overdue fallback lookup matching individual scoring
            overdue_map = {
                str(sid): float(tot or 0.0)
                for sid, tot in conn.execute(
                    """
                    SELECT sme_id, COALESCE(SUM(CAST(con_lai_vnd AS REAL)), 0.0)
                    FROM accounts_receivable
                    WHERE trang_thai = 'qua_han'
                    GROUP BY sme_id
                    """
                ).fetchall()
            }
            case_rows = conn.execute(
                """
                SELECT sme_id,
                       CAST(tien_kha_dung_vnd AS REAL) AS cash,
                       CAST(chi_phi_van_hanh_thang_vnd AS REAL) AS opex,
                       CAST(doanh_thu_12_thang_vnd AS REAL) AS rev12,
                       co_hoa_don_dien_tu AS einv
                FROM working_capital_cases
                """
            ).fetchall()
        finally:
            conn.close()

        sorted_scores: list[float] = []
        for sme_id, cash, opex, rev12, einv in case_rows:
            sid = str(sme_id)
            runway = (float(cash or 0.0) / float(opex)) if (opex and float(opex) > 0) else 0.0
            inflow_ratio = (
                inflow_map.get(sid, 0.0) / float(rev12)
                if (rev12 and float(rev12) > 0)
                else None
            )
            cv = rev_cv_by_sme.get(sid)
            score, _ = _score_components(
                runway_months=runway,
                inflow_ratio=inflow_ratio,
                has_einv=bool(_safe_int(einv)),
                rev_cv=cv,
                ar_overdue_fallback=(overdue_map.get(sid, 0.0) == 0.0),
                weights=_BASE_WEIGHTS,
            )
            sorted_scores.append(score)
        sorted_scores.sort()

        _PORTFOLIO_CACHE[cache_key] = {
            "rev_cv_by_sme": rev_cv_by_sme,
            "sorted_scores": sorted_scores,
        }
        return _PORTFOLIO_CACHE[cache_key]


def _normalize_factors(
    *,
    runway_months: float,
    inflow_ratio: float | None,
    has_einv: bool,
    rev_cv: float | None,
    ar_overdue_fallback: bool,
) -> dict[str, tuple[float, float | None, str]]:
    """Return normalized [0, 1] ratios, raw value, and concise Vietnamese label."""
    runway_norm = min(1.0, max(0.0, runway_months / 2.0))

    if inflow_ratio is None:
        dq06_norm = 0.50
        dq06_label = "Độ khớp dòng tiền NH / doanh thu (DQ06): chưa có sao kê"
        dq06_raw = None
    elif 0.70 <= inflow_ratio <= 1.15:
        dq06_norm = 1.0
        dq06_label = "Độ khớp dòng tiền NH / doanh thu (DQ06 đạt 70–115%)"
        dq06_raw = round(inflow_ratio * 100.0, 2)
    elif 0.50 <= inflow_ratio < 0.70 or 1.15 < inflow_ratio <= 1.35:
        dq06_norm = 0.60
        dq06_label = "Độ khớp dòng tiền NH / doanh thu (DQ06 cận ngưỡng)"
        dq06_raw = round(inflow_ratio * 100.0, 2)
    else:
        dq06_norm = 0.25
        dq06_label = "Độ khớp dòng tiền NH / doanh thu (DQ06 lệch ngưỡng)"
        dq06_raw = round(inflow_ratio * 100.0, 2)

    einv_norm = 1.0 if has_einv else 0.25
    einv_label = "Minh bạch hóa đơn điện tử (NĐ 254/2026)"

    if rev_cv is not None:
        stab_norm = max(0.20, min(1.0, 1.0 - max(0.0, rev_cv - 0.05) / 0.45))
        stab_raw = round(rev_cv, 3)
        stab_label = "Độ ổn định doanh thu 12 tháng quá khứ (CV)"
    else:
        stab_norm = 1.0 if ar_overdue_fallback else 0.40
        stab_raw = 0.0 if ar_overdue_fallback else 1.0
        stab_label = "Ổn định thanh toán (dự phòng khi thiếu lịch sử 12 tháng)"

    return {
        "cash_runway": (runway_norm, round(runway_months, 2), "Sức bền tiền mặt (tháng OpEx)"),
        "dq06_bank_alignment": (dq06_norm, dq06_raw, dq06_label),
        "e_invoice_transparency": (einv_norm, 1.0 if has_einv else 0.0, einv_label),
        "past_cashflow_stability": (stab_norm, stab_raw, stab_label),
    }


def _score_components(
    *,
    runway_months: float,
    inflow_ratio: float | None,
    has_einv: bool,
    rev_cv: float | None,
    ar_overdue_fallback: bool,
    weights: dict[str, float],
) -> tuple[float, list[dict[str, Any]]]:
    norms = _normalize_factors(
        runway_months=runway_months,
        inflow_ratio=inflow_ratio,
        has_einv=has_einv,
        rev_cv=rev_cv,
        ar_overdue_fallback=ar_overdue_fallback,
    )
    w_sum = sum(weights.values()) or 100.0
    total = 0.0
    breakdown: list[dict[str, Any]] = []
    for key, (ratio, raw_val, label) in norms.items():
        max_pts = round(weights[key] / w_sum * 100.0, 2)
        pts = round(ratio * max_pts, 1)
        total += pts
        breakdown.append(
            {
                "factor": key,
                "label_vi": label,
                "raw_value": raw_val,
                "points": pts,
                "max_points": max_pts,
            }
        )
    return round(min(100.0, max(0.0, total)), 1), breakdown


def _compute_sensitivity_max_delta(
    *,
    base_score: float,
    runway_months: float,
    inflow_ratio: float | None,
    has_einv: bool,
    rev_cv: float | None,
    ar_overdue_fallback: bool,
) -> float:
    """Perturb each factor weight by ±20% (renormalized to 100) and report max score swing."""
    max_delta = 0.0
    for target_key in _BASE_WEIGHTS:
        for mult in (0.8, 1.2):
            perturbed = {
                k: (v * mult if k == target_key else v) for k, v in _BASE_WEIGHTS.items()
            }
            p_score, _ = _score_components(
                runway_months=runway_months,
                inflow_ratio=inflow_ratio,
                has_einv=has_einv,
                rev_cv=rev_cv,
                ar_overdue_fallback=ar_overdue_fallback,
                weights=perturbed,
            )
            max_delta = max(max_delta, abs(p_score - base_score))
    return round(max_delta, 1)


def _percentile_rank(score: float, sorted_scores: list[float]) -> float | None:
    if not sorted_scores:
        return None
    count_le = 0
    for s in sorted_scores:
        if s <= score:
            count_le += 1
        else:
            break
    return round(count_le / len(sorted_scores) * 100.0, 1)


def compute_cashflow_health_signal(
    sme_id: str,
    case: dict[str, Any],
    wc: dict[str, Any],
) -> AltCreditRiskSignal:
    """Compute transparent Cold-Start Cashflow Health Score (0-100, NOT PD, NO fake SHAP)."""
    ref_date = str(case.get("reference_date") or REFERENCE_DATE_DEFAULT)
    cache = _load_portfolio_health_cache(ref_date)
    runway = float(wc.get("cash_runway_months") or 0.0)
    inflow_ratio_raw = wc.get("inflow_ratio")
    inflow_ratio = float(inflow_ratio_raw) if inflow_ratio_raw is not None else None
    has_einv = bool(_safe_int(case.get("co_hoa_don_dien_tu")))
    rev_cv = cache["rev_cv_by_sme"].get(sme_id)
    ar_overdue_fallback = _safe_int(case.get("ar_overdue_vnd")) == 0

    health_score, breakdown = _score_components(
        runway_months=runway,
        inflow_ratio=inflow_ratio,
        has_einv=has_einv,
        rev_cv=rev_cv,
        ar_overdue_fallback=ar_overdue_fallback,
        weights=_BASE_WEIGHTS,
    )
    max_delta = _compute_sensitivity_max_delta(
        base_score=health_score,
        runway_months=runway,
        inflow_ratio=inflow_ratio,
        has_einv=has_einv,
        rev_cv=rev_cv,
        ar_overdue_fallback=ar_overdue_fallback,
    )
    rank_pct = _percentile_rank(health_score, cache["sorted_scores"])
    risk_score = round(max(0.0, min(1.0, 1.0 - health_score / 100.0)), 2)
    tier = "LOW" if health_score >= 70.0 else ("MEDIUM" if health_score >= 45.0 else "HIGH")

    return AltCreditRiskSignal(
        status="cold_start",
        risk_score=risk_score,
        risk_tier=tier,
        cashflow_health_score=health_score,
        priority_rank_pct=rank_pct,
        uses_cic_or_bctc=False,
        top_shap_factors=[],
        score_breakdown=breakdown,
        sensitivity_max_delta=max_delta,
    )
