"""Deterministic 26-week cashflow engine, CFaR Monte Carlo, WC metrics, and What-If."""

from __future__ import annotations

import hashlib
import math
import statistics
from datetime import date
from typing import Any

import numpy as np

from src.core.params import (
    DAYS_IN_MONTH,
    HKD_DQ06_MAX_RATIO,
    HKD_DQ06_MIN_RATIO,
    LUMPY_SPIKE_MULTIPLIER,
    REFERENCE_DATE_DEFAULT,
    SAFETY_BUFFER_DAYS,
    SAFETY_BUFFER_FLOOR_VND,
)


def ceil_million(value: float) -> int:
    """Round a positive VND shortfall up to clean 1,000,000 VND increments (R-03)."""
    if value <= 0:
        return 0
    return int(math.ceil(value / 1_000_000) * 1_000_000)


def compute_safety_buffer(opex_month_vnd: int) -> int:
    """Maintain 14 days of operating runway with a 30M VND floor (R-02)."""
    raw = round((SAFETY_BUFFER_DAYS / DAYS_IN_MONTH) * opex_month_vnd / 1000) * 1000
    return max(int(raw), SAFETY_BUFFER_FLOOR_VND)


def _parse_iso_date(val: str | None) -> date | None:
    if not val:
        return None
    try:
        return date.fromisoformat(val.strip())
    except ValueError:
        return None


def compute_monte_carlo_cfar(
    opening_balance_vnd: int,
    weekly_rows: list[dict[str, Any]],
    *,
    sme_id: str = "",
    n_sims: int = 500,
) -> list[dict[str, int]]:
    """Simulate 500 correlated weekly paths to compute P50 / P90 / P95 Cashflow-at-Risk."""
    if not weekly_rows:
        return []

    seed = int(hashlib.sha256(sme_id.encode("utf-8")).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)

    n_weeks = len(weekly_rows)
    base_in = np.array([float(r["thu_ky_vong_vnd"]) for r in weekly_rows], dtype=np.float64)
    base_out = np.array([float(r["chi_ky_vong_vnd"]) for r in weekly_rows], dtype=np.float64)

    # Correlated inflow/outflow perturbations plus 15% probability of 1-week 25% AR slippage
    in_noise = rng.normal(loc=1.0, scale=0.075, size=(n_sims, n_weeks))
    out_noise = rng.normal(loc=1.0, scale=0.04, size=(n_sims, n_weeks))
    in_noise = np.clip(in_noise, 0.70, 1.25)
    out_noise = np.clip(out_noise, 0.85, 1.25)

    sim_in = base_in[None, :] * in_noise
    sim_out = base_out[None, :] * out_noise

    slip_mask = rng.random(size=(n_sims, n_weeks)) < 0.15
    slipped = np.where(slip_mask, sim_in * 0.25, 0.0)
    sim_in = sim_in - slipped
    sim_in[:, 1:] += slipped[:, :-1]

    balances = float(opening_balance_vnd) + np.cumsum(sim_in - sim_out, axis=1)
    p50 = np.percentile(balances, 50, axis=0)
    p90 = np.percentile(balances, 10, axis=0)
    p95 = np.percentile(balances, 5, axis=0)

    out: list[dict[str, int]] = []
    for i in range(n_weeks):
        v50 = round(p50[i])
        v90 = min(v50, round(p90[i]))
        v95 = min(v90, round(p95[i]))
        out.append(
            {
                "cfar_p50_vnd": v50,
                "cfar_p90_vnd": v90,
                "cfar_p95_vnd": v95,
            }
        )
    return out


def compute_cashflow_26w(
    opening_balance_vnd: int,
    weekly_rows: list[dict[str, Any]],
    opex_month_vnd: int,
    *,
    sme_id: str = "",
    reference_date: str = REFERENCE_DATE_DEFAULT,
    critical_payment_date: str = "",
    with_cfar: bool = True,
) -> dict[str, Any]:
    """Compute exact B(k) trajectory (R-01..R-05), lumpy spikes (R-22), and CFaR bands."""
    safety_buffer = compute_safety_buffer(opex_month_vnd)
    b = int(opening_balance_vnd)

    min_26w_bal: int | None = None
    min_26w_week = 1
    min_13w_bal: int | None = None
    min_13w_week = 1
    first_neg_week: int | None = None
    first_below_buffer_week: int | None = None

    cfar_series = (
        compute_monte_carlo_cfar(opening_balance_vnd, weekly_rows, sme_id=sme_id)
        if with_cfar
        else [{"cfar_p50_vnd": 0, "cfar_p90_vnd": 0, "cfar_p95_vnd": 0} for _ in weekly_rows]
    )

    inflows = [int(r["thu_ky_vong_vnd"]) for r in weekly_rows]
    outflows = [int(r["chi_ky_vong_vnd"]) for r in weekly_rows]
    med_in = statistics.median(inflows) if inflows else 0
    med_out = statistics.median(outflows) if outflows else 0

    points: list[dict[str, Any]] = []
    lumpy_spike_weeks: list[int] = []
    week_map: dict[int, dict[str, Any]] = {}

    for idx, row in enumerate(weekly_rows):
        tuan = int(row["tuan"])
        thu = int(row["thu_ky_vong_vnd"])
        chi = int(row["chi_ky_vong_vnd"])
        b = b + thu - chi

        if first_neg_week is None and b < 0:
            first_neg_week = tuan
        if first_below_buffer_week is None and b < safety_buffer:
            first_below_buffer_week = tuan
        if min_26w_bal is None or b < min_26w_bal:
            min_26w_bal = b
            min_26w_week = tuan
        if tuan <= 13 and (min_13w_bal is None or b < min_13w_bal):
            min_13w_bal = b
            min_13w_week = tuan

        if (med_in > 0 and thu >= LUMPY_SPIKE_MULTIPLIER * med_in) or (
            med_out > 0 and chi >= LUMPY_SPIKE_MULTIPLIER * med_out
        ):
            lumpy_spike_weeks.append(tuan)

        # Deterministic seasonal placeholder until Layer B (src/ml/) attaches live overlay
        overlay = round(b * (0.94 if 5 <= tuan <= 8 else 1.0))
        cfar = cfar_series[idx]
        point = {
            "tuan": tuan,
            "ngay_bat_dau": str(row.get("ngay_bat_dau", "")),
            "ngay_ket_thuc": str(row.get("ngay_ket_thuc", "")),
            "thu_ky_vong_vnd": thu,
            "chi_ky_vong_vnd": chi,
            "so_du_cuoi_vnd": b,
            "safety_buffer_vnd": safety_buffer,
            "ml_seasonal_overlay_vnd": overlay,
            "cfar_p50_vnd": cfar["cfar_p50_vnd"] if with_cfar else b,
            "cfar_p90_vnd": cfar["cfar_p90_vnd"] if with_cfar else b,
            "cfar_p95_vnd": cfar["cfar_p95_vnd"] if with_cfar else b,
        }
        points.append(point)
        week_map[tuan] = point

    min_bal_final = int(min_26w_bal or 0)
    min_13_final = int(min_13w_bal or 0)
    factual_deficit_26w = max(0, -min_bal_final)
    need_26w = ceil_million(max(0, safety_buffer - min_bal_final))
    need_13w = ceil_million(max(0, safety_buffer - min_13_final))

    # Sustained recovery week: first week after all below-buffer weeks have cleared
    recovery_week: int | None = None
    if need_26w > 0 and points:
        last_below = max((p["tuan"] for p in points if p["so_du_cuoi_vnd"] < safety_buffer), default=0)
        if last_below < points[-1]["tuan"]:
            recovery_week = last_below + 1

    persistent_gap_flag = need_26w > 0 and recovery_week is None

    # R-05: Need date alignment
    need_date: str | None = None
    days_until_need_date: int | None = None
    explicit_critical_days: int | None = None
    ref_d = _parse_iso_date(reference_date) or date.fromisoformat(REFERENCE_DATE_DEFAULT)
    crit_d = _parse_iso_date(critical_payment_date)
    if crit_d is not None:
        explicit_critical_days = (crit_d - ref_d).days

    if need_26w > 0 and first_below_buffer_week is not None and first_below_buffer_week in week_map:
        w_row = week_map[first_below_buffer_week]
        w_start = _parse_iso_date(w_row["ngay_bat_dau"])
        w_end = _parse_iso_date(w_row["ngay_ket_thuc"])
        if crit_d is not None and w_start is not None and w_end is not None and w_start <= crit_d <= w_end:
            need_date = crit_d.isoformat()
        elif w_start is not None:
            need_date = w_start.isoformat()
        elif crit_d is not None:
            need_date = crit_d.isoformat()

        if need_date is not None:
            need_d = _parse_iso_date(need_date)
            if need_d is not None:
                days_until_need_date = (need_d - ref_d).days

    return {
        "safety_buffer_vnd": safety_buffer,
        "min_26w_bal_vnd": min_bal_final,
        "min_26w_week": min_26w_week,
        "min_13w_bal_vnd": min_13_final,
        "min_13w_week": min_13w_week,
        "first_neg_week": first_neg_week,
        "first_below_buffer_week": first_below_buffer_week,
        "factual_deficit_26w_vnd": factual_deficit_26w,
        "need_with_buffer_26w_vnd": need_26w,
        "need_with_buffer_13w_vnd": need_13w,
        "recovery_week": recovery_week,
        "persistent_gap_flag": persistent_gap_flag,
        "need_date": need_date,
        "days_until_need_date": days_until_need_date,
        "explicit_critical_days": explicit_critical_days,
        "lumpy_spike_weeks": lumpy_spike_weeks,
        "points": points,
    }


def compute_working_capital_metrics(
    case: dict[str, Any],
    ar_rows: list[dict[str, Any]],
    ap_rows: list[dict[str, Any]],
    bank_inflows_12m_vnd: int | None = None,
) -> dict[str, Any]:
    """Compute DSO, DPO, DIO, CCC, cash runway, debt/revenue, and HKD DQ06 (R-23)."""
    rev_12m = max(1, int(case.get("doanh_thu_12_thang_vnd", 0)))
    gm = float(case.get("loi_nhuan_gop_pct", 0.0))
    opex_month = max(1, int(case.get("chi_phi_van_hanh_thang_vnd", 0)))
    cash = int(case.get("tien_kha_dung_vnd", 0))
    debt = int(case.get("du_no_hien_huu_vnd", 0))
    cogs_12m = max(1.0, rev_12m * max(0.05, 1.0 - gm))

    open_ar = sum(int(r.get("con_lai_vnd", 0)) for r in ar_rows)
    open_ap = sum(int(r.get("con_lai_vnd", 0)) for r in ap_rows)
    inv_vnd = (
        int(case.get("gia_tri_tsbd_vnd", 0))
        if case.get("loai_tsbd") == "hang_ton"
        else 0
    )

    dso_days = round((open_ar / rev_12m) * 365.0, 1)
    dpo_days = round((open_ap / cogs_12m) * 365.0, 1)
    dio_days = round((inv_vnd / cogs_12m) * 365.0, 1) if inv_vnd > 0 else 0.0
    ccc_days = round(dso_days + dio_days - dpo_days, 1)

    net_wc = max(1, open_ar + inv_vnd - open_ap)
    wc_turnover = round(rev_12m / net_wc, 2)
    cash_runway_months = round(cash / opex_month, 2)
    debt_to_revenue_ratio = round(debt / rev_12m, 2)

    is_hkd = case.get("loai_hinh") == "Hộ kinh doanh"
    inflow_ratio: float | None = None
    dq06_passed: bool | None = None
    if is_hkd and bank_inflows_12m_vnd is not None and bank_inflows_12m_vnd > 0:
        inflow_ratio = round(bank_inflows_12m_vnd / rev_12m, 4)
        dq06_passed = HKD_DQ06_MIN_RATIO <= inflow_ratio <= HKD_DQ06_MAX_RATIO

    return {
        "dso_days": dso_days,
        "dpo_days": dpo_days,
        "dio_days": dio_days,
        "ccc_days": ccc_days,
        "wc_turnover": wc_turnover,
        "cash_runway_months": cash_runway_months,
        "debt_to_revenue_ratio": debt_to_revenue_ratio,
        "hkd_inflow_to_revenue_ratio": inflow_ratio,
        "dq06_passed": dq06_passed,
    }


def simulate_what_if_cashflow(
    bundle: dict[str, Any],
    *,
    ar_delay_weeks: int = 0,
    revenue_shock_pct: float = 0.0,
    supplier_extension_days: int = 0,
    owner_equity_vnd: int = 0,
) -> dict[str, Any]:
    """Re-run full deterministic B(k) + CFaR engine under What-If parameters."""
    case = bundle["case"]
    base_rows = bundle["weekly_rows"]
    n = len(base_rows)

    base_in = [int(r["thu_ky_vong_vnd"]) for r in base_rows]
    base_out = [int(r["chi_ky_vong_vnd"]) for r in base_rows]

    # 1. Revenue shock scaling
    scale = max(0.0, 1.0 + revenue_shock_pct / 100.0)
    scaled_in = [max(0, round(v * scale)) for v in base_in]

    # 2. AR delay shift (shifts inflows forward by `ar_delay_weeks`)
    d_in = max(0, int(ar_delay_weeks))
    adj_in = [0 if i < d_in else scaled_in[i - d_in] for i in range(n)]

    # 3. Supplier extension (shifts outflows forward by days // 7 + fractional days)
    ext_days = max(0, int(supplier_extension_days))
    full_w = ext_days // 7
    frac = (ext_days % 7) / 7.0
    adj_out = [0] * n
    for i, val in enumerate(base_out):
        dst = i + full_w
        if dst < n:
            stay = round(val * (1.0 - frac))
            adj_out[dst] += stay
            if dst + 1 < n:
                adj_out[dst + 1] += val - stay

    adj_rows: list[dict[str, Any]] = []
    for i, r in enumerate(base_rows):
        adj_rows.append(
            {
                "tuan": r["tuan"],
                "ngay_bat_dau": r.get("ngay_bat_dau", ""),
                "ngay_ket_thuc": r.get("ngay_ket_thuc", ""),
                "thu_ky_vong_vnd": adj_in[i],
                "chi_ky_vong_vnd": adj_out[i],
            }
        )

    adj_opening = int(case["tien_kha_dung_vnd"]) + max(0, int(owner_equity_vnd))
    return compute_cashflow_26w(
        opening_balance_vnd=adj_opening,
        weekly_rows=adj_rows,
        opex_month_vnd=int(case["chi_phi_van_hanh_thang_vnd"]),
        sme_id=str(case["sme_id"]),
        reference_date=str(case.get("reference_date") or REFERENCE_DATE_DEFAULT),
        critical_payment_date=str(case.get("ngay_chi_trong_yeu") or ""),
        with_cfar=True,
    )
