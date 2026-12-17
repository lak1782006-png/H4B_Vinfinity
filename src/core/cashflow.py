"""Deterministic 26-week cashflow engine, CFaR Monte Carlo, WC metrics, and What-If."""

from __future__ import annotations

import hashlib
import math
import statistics
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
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
    URGENT_DAYS_THRESHOLD,
)


def round_half_up_int(value: Decimal | float) -> int:
    """Round a scalar to the nearest integer using standard half-up rounding."""
    d = value if isinstance(value, Decimal) else Decimal(str(value))
    return int(d.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def round_half_up_1000(value: Decimal | float) -> int:
    """Round a VND amount to the nearest 1,000 VND using half-up rounding (R-02)."""
    d = value if isinstance(value, Decimal) else Decimal(str(value))
    return int((d / Decimal(1000)).quantize(Decimal(1), rounding=ROUND_HALF_UP) * Decimal(1000))


def ceil_million(value: float) -> int:
    """Round a positive VND shortfall up to clean 1,000,000 VND increments (R-03)."""
    if value <= 0:
        return 0
    return int(math.ceil(value / 1_000_000) * 1_000_000)


def compute_safety_buffer(opex_month_vnd: int) -> int:
    """Maintain 14 days of operating runway with a 30M VND floor (R-02)."""
    raw = round_half_up_1000(
        (Decimal(SAFETY_BUFFER_DAYS) / Decimal(DAYS_IN_MONTH)) * Decimal(opex_month_vnd)
    )
    return max(raw, SAFETY_BUFFER_FLOOR_VND)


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

        # Neutral baseline overlay (D-13 / BRD §9.3C: no fabricated 0.94 overlay onto B(k))
        overlay = b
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

    if not points:
        raise ValueError("Thiếu dữ liệu dự báo dòng tiền 26 tuần hợp lệ (R-01/R-03).")

    min_bal_final = int(min_26w_bal or 0)
    min_13_final = int(min_13w_bal or 0)
    factual_deficit_26w = max(0, -min_bal_final)
    need_26w = ceil_million(max(0, safety_buffer - min_bal_final))
    need_13w = ceil_million(max(0, safety_buffer - min_13_final))

    # D04 UC-02 / Appendix D.1: Distinguish first-episode restoration, recurrence, and after-global-trough recovery
    first_restoration_week: int | None = None
    recurrence_flag = False
    if first_below_buffer_week is not None:
        first_restoration_week = next(
            (
                p["tuan"]
                for p in points
                if p["tuan"] > first_below_buffer_week and p["so_du_cuoi_vnd"] >= safety_buffer
            ),
            None,
        )
        if first_restoration_week is not None:
            recurrence_flag = any(
                p["tuan"] > first_restoration_week and p["so_du_cuoi_vnd"] < safety_buffer
                for p in points
            )

    # After-global-trough recovery week: strictly after earliest global trough (min_26w_week) with B(k) >= S
    recovery_week: int | None = None
    if need_26w > 0 and points:
        recovery_week = next(
            (
                p["tuan"]
                for p in points
                if p["tuan"] > min_26w_week and p["so_du_cuoi_vnd"] >= safety_buffer
            ),
            None,
        )

    persistent_gap_flag = need_26w > 0 and recovery_week is None

    # R-05: Need date alignment (assessment date inclusive through first below-buffer week end inclusive)
    need_date: str | None = None
    need_date_from_critical_bill = False
    days_until_need_date: int | None = None
    explicit_critical_days: int | None = None
    ref_d = _parse_iso_date(reference_date) or date.fromisoformat(REFERENCE_DATE_DEFAULT)
    crit_d = _parse_iso_date(critical_payment_date)
    if crit_d is not None:
        explicit_critical_days = (crit_d - ref_d).days
    critical_bill_within_4d = bool(
        explicit_critical_days is not None and 0 <= explicit_critical_days <= URGENT_DAYS_THRESHOLD
    )

    if need_26w > 0 and first_below_buffer_week is not None and first_below_buffer_week in week_map:
        w_row = week_map[first_below_buffer_week]
        w_start = _parse_iso_date(w_row["ngay_bat_dau"])
        w_end = _parse_iso_date(w_row["ngay_ket_thuc"])
        if crit_d is not None and w_end is not None and ref_d <= crit_d <= w_end:
            need_date = crit_d.isoformat()
            need_date_from_critical_bill = True
        elif w_start is not None:
            need_date = max(w_start, ref_d).isoformat()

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
        "first_restoration_week": first_restoration_week,
        "recurrence_flag": recurrence_flag,
        "factual_deficit_26w_vnd": factual_deficit_26w,
        "need_with_buffer_26w_vnd": need_26w,
        "need_with_buffer_13w_vnd": need_13w,
        "recovery_week": recovery_week,
        "persistent_gap_flag": persistent_gap_flag,
        "need_date": need_date,
        "need_date_from_critical_bill": need_date_from_critical_bill,
        "days_until_need_date": days_until_need_date,
        "explicit_critical_days": explicit_critical_days,
        "critical_bill_within_4d": critical_bill_within_4d,
        "lumpy_spike_weeks": lumpy_spike_weeks,
        "points": points,
    }


def compute_working_capital_metrics(
    case: dict[str, Any],
    ar_rows: list[dict[str, Any]],
    ap_rows: list[dict[str, Any]],
    bank_inflows_12m_vnd: int | None = None,
) -> dict[str, Any]:
    """Compute DSO, DPO, DIO (proxy disclosure), CCC, turnover (365/CCC), and HKD DQ06 (R-23)."""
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
    inventory_data_available = inv_vnd > 0

    dso_days = round((open_ar / rev_12m) * 365.0, 1)
    dpo_days = round((open_ap / cogs_12m) * 365.0, 1)
    dio_days: float | None = (
        round((inv_vnd / cogs_12m) * 365.0, 1) if inventory_data_available else None
    )
    ccc_days = round(dso_days + (dio_days or 0.0) - dpo_days, 1)

    # BRD §9.1 / D04 UC-02: turnover = 365 / CCC when positive; unavailable when CCC <= 0
    wc_turnover: float | None = round(365.0 / ccc_days, 2) if ccc_days > 0 else None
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
        "dio_is_proxy": inventory_data_available,
        "inventory_data_available": inventory_data_available,
        "ccc_days": ccc_days,
        "ccc_incomplete_inventory": not inventory_data_available,
        "wc_turnover": wc_turnover,
        "cash_runway_months": cash_runway_months,
        "debt_to_revenue_ratio": debt_to_revenue_ratio,
        "hkd_inflow_to_revenue_ratio": inflow_ratio,
        "dq06_passed": dq06_passed,
    }


def _find_week_index_for_date(base_rows: list[dict[str, Any]], target_d: date) -> int | None:
    target_iso = target_d.isoformat()
    for idx, row in enumerate(base_rows):
        w_start = str(row.get("ngay_bat_dau", ""))
        w_end = str(row.get("ngay_ket_thuc", ""))
        if w_start and w_end and w_start <= target_iso <= w_end:
            return idx
    return None


def simulate_what_if_cashflow(
    bundle: dict[str, Any],
    *,
    ar_delay_weeks: int = 0,
    revenue_shock_pct: float = 0.0,
    supplier_extension_days: int = 0,
    owner_equity_vnd: int = 0,
    invoice_id: str | None = None,
    bill_id: str | None = None,
    with_cfar: bool = True,
) -> dict[str, Any]:
    """Re-run full deterministic B(k) + CFaR engine under What-If parameters.

    Supports both aggregate weekly shocks and targeted single-invoice AR delay (`invoice_id`)
    or exact-calendar AP extension (`bill_id`) per BRD §9.4B/D and D04 UC-03 (AC-03-01, AC-03-04).
    """
    case = bundle["case"]
    base_rows = bundle["weekly_rows"]
    n = len(base_rows)

    base_in = [int(r["thu_ky_vong_vnd"]) for r in base_rows]
    base_out = [int(r["chi_ky_vong_vnd"]) for r in base_rows]

    # 1. Revenue shock scaling (Decimal half-up R-02)
    scale_dec = max(Decimal(0), Decimal(1) + Decimal(str(revenue_shock_pct)) / Decimal(100))
    scaled_in = [max(0, round_half_up_int(Decimal(v) * scale_dec)) for v in base_in]

    # 2. AR delay shift: single named invoice vs aggregate weekly inflows
    d_in = max(0, int(ar_delay_weeks))
    beyond_w26_inflows_vnd = 0
    selector_warnings: list[str] = []
    selector_error: str | None = None
    adjusted_ar_rows = [dict(r) for r in bundle.get("ar_rows", [])]
    adjusted_ap_rows = [dict(r) for r in bundle.get("ap_rows", [])]

    if invoice_id is not None:
        clean_inv = invoice_id.strip()
        adj_in = list(scaled_in)
        if not clean_inv:
            selector_error = "Mã hóa đơn AR (invoice_id) không được để trống."
        elif d_in <= 0:
            selector_error = f"Cần chọn ar_delay_weeks > 0 khi chỉ định hóa đơn '{clean_inv}'."
        else:
            target_idx = next(
                (
                    idx
                    for idx, r in enumerate(adjusted_ar_rows)
                    if str(r.get("invoice_id")) == clean_inv
                ),
                None,
            )
            if target_idx is None:
                selector_error = f"Không tìm thấy hóa đơn AR '{clean_inv}' trong danh mục mở."
                selector_warnings.append(selector_error)
            else:
                target_ar = adjusted_ar_rows[target_idx]
                ar_amt = int(target_ar.get("con_lai_vnd", 0))
                ar_amt_eff = round_half_up_int(Decimal(ar_amt) * scale_dec)
                ar_d = _parse_iso_date(str(target_ar.get("ngay_thu_du_kien", "")))
                src_idx = _find_week_index_for_date(base_rows, ar_d) if ar_d else None
                if ar_d is None or src_idx is None:
                    selector_error = (
                        f"Hóa đơn '{clean_inv}' có ngày dự kiến thu ngoài khung W1–W26."
                    )
                    selector_warnings.append(selector_error)
                elif ar_amt_eff > 0:
                    removable = min(adj_in[src_idx], ar_amt_eff)
                    if removable < ar_amt_eff:
                        selector_warnings.append(
                            f"Dòng thu tuần nguồn nhỏ hơn giá trị hóa đơn '{clean_inv}'; chỉ dịch {removable:,} VND."
                        )
                    adj_in[src_idx] -= removable
                    dst_idx = src_idx + d_in
                    target_ar["ngay_thu_du_kien"] = (ar_d + timedelta(weeks=d_in)).isoformat()
                    if dst_idx < n:
                        adj_in[dst_idx] += removable
                    else:
                        beyond_w26_inflows_vnd += removable
    elif d_in > 0:
        adj_in = [0 if i < d_in else scaled_in[i - d_in] for i in range(n)]
        beyond_w26_inflows_vnd = sum(scaled_in[max(0, n - d_in) :])
    else:
        adj_in = scaled_in

    # 3. Supplier extension: exact calendar-date move on named AP bill vs aggregate weekly shift
    ext_days = max(0, int(supplier_extension_days))
    beyond_w26_liabilities: list[dict[str, Any]] = []
    effective_critical_date = str(case.get("ngay_chi_trong_yeu") or "")

    if bill_id is not None:
        clean_bill = bill_id.strip()
        adj_out = list(base_out)
        if not clean_bill:
            selector_error = selector_error or "Mã hóa đơn NCC (bill_id) không được để trống."
        elif ext_days <= 0:
            selector_error = (
                selector_error
                or f"Cần chọn supplier_extension_days > 0 khi chỉ định hóa đơn NCC '{clean_bill}'."
            )
        else:
            target_idx = next(
                (
                    idx
                    for idx, r in enumerate(adjusted_ap_rows)
                    if str(r.get("bill_id")) == clean_bill
                ),
                None,
            )
            if target_idx is None:
                selector_error = (
                    selector_error or f"Không tìm thấy hóa đơn NCC '{clean_bill}' trong danh mục mở."
                )
                selector_warnings.append(selector_error)
            else:
                target_ap = adjusted_ap_rows[target_idx]
                ap_amt = int(target_ap.get("con_lai_vnd", 0))
                orig_d = _parse_iso_date(str(target_ap.get("han_thanh_toan", "")))
                src_idx = _find_week_index_for_date(base_rows, orig_d) if orig_d else None
                if orig_d is None or src_idx is None:
                    selector_error = (
                        selector_error
                        or f"Hóa đơn NCC '{clean_bill}' có hạn thanh toán ngoài khung W1–W26."
                    )
                    selector_warnings.append(selector_error)
                elif ap_amt > 0:
                    removable = min(adj_out[src_idx], ap_amt)
                    if removable < ap_amt:
                        selector_warnings.append(
                            f"Dòng chi tuần nguồn nhỏ hơn hóa đơn '{clean_bill}'; chỉ dời {removable:,} VND."
                        )
                    adj_out[src_idx] -= removable
                    new_d = orig_d + timedelta(days=ext_days)
                    target_ap["han_thanh_toan"] = new_d.isoformat()
                    dst_idx = _find_week_index_for_date(base_rows, new_d)
                    if dst_idx is not None:
                        adj_out[dst_idx] += removable
                    else:
                        beyond_w26_liabilities.append(
                            {
                                "bill_id": clean_bill,
                                "amount_vnd": removable,
                                "original_due_date": orig_d.isoformat(),
                                "revised_due_date": new_d.isoformat(),
                            }
                        )
                    other_same_day_bill = any(
                        idx != target_idx
                        and str(r.get("han_thanh_toan", "")) == orig_d.isoformat()
                        and int(r.get("con_lai_vnd", 0)) >= ap_amt
                        for idx, r in enumerate(adjusted_ap_rows)
                    )
                    if effective_critical_date == orig_d.isoformat() and not other_same_day_bill:
                        effective_critical_date = new_d.isoformat() if dst_idx is not None else ""
    elif ext_days > 0:
        full_w = ext_days // 7
        frac_dec = Decimal(ext_days % 7) / Decimal(7)
        adj_out = [0] * n
        for i, val in enumerate(base_out):
            dst = i + full_w
            if dst < n:
                stay = round_half_up_int(Decimal(val) * (Decimal(1) - frac_dec))
                adj_out[dst] += stay
                if dst + 1 < n:
                    adj_out[dst + 1] += val - stay
                elif val - stay > 0:
                    beyond_w26_liabilities.append(
                        {"bill_id": "AGGREGATE_OUTFLOW", "amount_vnd": val - stay}
                    )
            elif val > 0:
                beyond_w26_liabilities.append({"bill_id": "AGGREGATE_OUTFLOW", "amount_vnd": val})
        selector_warnings.append(
            "Gia hạn NCC tổng hợp dịch chuyển toàn bộ dòng chi kỳ vọng (kể cả lương/thuê)."
        )
    else:
        adj_out = base_out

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
    res = compute_cashflow_26w(
        opening_balance_vnd=adj_opening,
        weekly_rows=adj_rows,
        opex_month_vnd=int(case["chi_phi_van_hanh_thang_vnd"]),
        sme_id=str(case["sme_id"]),
        reference_date=str(case.get("reference_date") or REFERENCE_DATE_DEFAULT),
        critical_payment_date=effective_critical_date,
        with_cfar=with_cfar,
    )
    res["beyond_w26_inflows_vnd"] = beyond_w26_inflows_vnd
    res["beyond_w26_liabilities"] = beyond_w26_liabilities
    res["selector_warnings"] = selector_warnings
    res["selector_error"] = selector_error
    res["adjusted_ar_rows"] = adjusted_ar_rows
    res["adjusted_ap_rows"] = adjusted_ap_rows
    res["effective_critical_date"] = effective_critical_date
    return res
