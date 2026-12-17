"""Deterministic Appendix A eligibility, scoring, SciPy MILP optimizer, and decision engine."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from backend.schemas import (
    BlendedFacilityPlan,
    ChecklistItem,
    DecisionPackage,
    ProductOption,
    RecommendationTypeEnum,
)
from src.core.cashflow import round_half_up_int
from src.core.data_loader import as_float, as_int
from src.core.params import (
    CIC_RATE_COEFF,
    CIRCULAR_29_LIVING_EXEMPT_VND,
    COST_SCORE_CEILING_RATIO,
    COVERAGE_FINANCE_MIN,
    COVERAGE_PARTIAL_MIN,
    LATE_DISBURSEMENT_TIMING_SCORE,
    MAX_BLENDED_FACILITIES,
    MIN_DAYS_OF_USE,
    MIN_FACILITY_VND,
    NON_CREDIT_EARLY_PAY_DISCOUNT,
    PVPB_REV_UNSECURED_CAP_VND,
    PVPB_REV_UNSECURED_MIN_REV_VND,
    RATE_ROUND_DECIMALS,
    REFERENCE_DATE_DEFAULT,
    SCORING_WEIGHTS_NORMAL,
    SCORING_WEIGHTS_URGENT,
    STACKING_COVERAGE_MAX,
    STACKING_COVERAGE_MIN,
    STRUCTURAL_MARGIN_GAP_MIN,
    TENOR_EXCLUDE_RATIO,
    TENOR_PENALTY_PTS,
    TENOR_PENALTY_RATIO,
    W1_TIMING_CAP_DAYS,
    YOUNG_FIRM_COEFF_ADD,
    YOUNG_FIRM_YEARS,
)

_HARD_COLLATERAL_TYPES = {"bat_dong_san", "may_moc", "so_tiet_kiem"}
_INV_OR_HARD_COLLATERAL_TYPES = _HARD_COLLATERAL_TYPES | {"hang_ton"}
_AGRI_COLLATERAL_TYPES = {"dat_nong_nghiep", "kho_nong_san"}


def evaluate_appendix_a_all(
    case_row: Mapping[str, Any], prod: Mapping[str, Any]
) -> tuple[bool, list[str], list[dict[str, str]]]:
    """Evaluate all 10 binding Appendix A rules (A1-A10) independently without short-circuiting."""
    failures: list[dict[str, str]] = []
    scope = str(case_row["pham_vi_tu_van"])
    loai_hinh = str(case_row["loai_hinh"])
    prod_id = str(prod["ma_san_pham"])
    prod_scope = str(prod["pham_vi"])
    prod_bank = str(prod["nha_cung_cap"])
    prod_target = str(prod["doi_tuong"])

    # Condition 1: Advisory scope & segmentation
    is_hkd = loai_hinh == "Hộ kinh doanh"
    if scope == "thi_truong" and prod_scope == "tu_van_vpbank":
        failures.append({"rule": "A1", "reason": "Sản phẩm nằm ngoài phạm vi tư vấn thị trường"})
    elif scope == "chi_vpbank" and prod_bank != "VPBank":
        failures.append({"rule": "A1", "reason": "Hồ sơ chỉ tư vấn sản phẩm VPBank"})
    elif is_hkd and prod_target == "doanh_nghiep":
        failures.append({"rule": "A1", "reason": "Sản phẩm chỉ dành cho doanh nghiệp"})
    elif not is_hkd and prod_target == "ho_kinh_doanh":
        failures.append({"rule": "A1", "reason": "Sản phẩm chỉ dành cho hộ kinh doanh"})

    # Condition 2: CIC & overdue debt
    cic = as_int(case_row["nhom_no_cic"])
    overdue = as_int(case_row["no_qua_han"])
    cic_max = as_int(prod["cic_toi_da"])
    if overdue == 1 or cic > cic_max:
        failures.append({"rule": "A2", "reason": "Không đạt điều kiện CIC hoặc đang có nợ quá hạn"})

    # Condition 3: Operating time
    months = as_int(case_row["so_thang_hoat_dong"])
    years = as_int(case_row["so_nam_hoat_dong"])
    min_months = as_int(prod["so_thang_hoat_dong_toi_thieu"])
    min_years = as_int(prod["so_nam_hoat_dong_toi_thieu"])
    if months < min_months or years < min_years:
        failures.append({"rule": "A3", "reason": "Chưa đủ thời gian hoạt động tối thiểu"})

    # Condition 4: 12-month revenue
    rev = as_int(case_row["doanh_thu_12_thang_vnd"])
    min_rev = as_int(prod["doanh_thu_toi_thieu_vnd"])
    if rev < min_rev:
        failures.append({"rule": "A4", "reason": "Doanh thu dưới mức tối thiểu của sản phẩm"})

    # Condition 5: Industry
    allowed_industries = str(prod["nganh_ap_dung"])
    if allowed_industries != "all" and str(case_row["ma_nganh"]) not in allowed_industries.split("|"):
        failures.append({"rule": "A5", "reason": "Sản phẩm không áp dụng cho ngành này"})

    # Condition 6: Product-specific flags
    if prod_id == "P-VPB-OD-HDDT" and as_int(case_row["co_hoa_don_dien_tu"]) == 0:
        failures.append({"rule": "A6", "reason": "Chưa có hóa đơn điện tử cho thấu chi"})
    if prod_id == "P-VPB-LIMIT" and str(case_row["ngan_hang_chinh"]) != "VPBank":
        failures.append({"rule": "A6", "reason": "Hạn mức hiện hữu không thuộc VPBank"})

    # Condition 7: Supply chain program
    if (
        as_int(prod["yeu_cau_chuong_trinh_scf"]) == 1
        and as_int(case_row["co_chuong_trinh_chuoi"]) == 0
    ):
        failures.append({"rule": "A7", "reason": "Người mua chưa mở chương trình tài trợ chuỗi"})

    # Condition 8: Collateral type requirements (R-08 includes kho_nong_san)
    loai_tsbd = str(case_row["loai_tsbd"])
    gia_tri_tsbd = as_int(case_row["gia_tri_tsbd_vnd"])
    req_tsbd = str(prod["yeu_cau_tsbd"])

    if req_tsbd == "cung" and (loai_tsbd not in _HARD_COLLATERAL_TYPES or gia_tri_tsbd <= 0):
        failures.append({"rule": "A8", "reason": "Thiếu tài sản bảo đảm cứng"})
    if req_tsbd == "hang_ton" and (
        loai_tsbd not in _INV_OR_HARD_COLLATERAL_TYPES or gia_tri_tsbd <= 0
    ):
        failures.append({"rule": "A8", "reason": "Không có hàng tồn hoặc tài sản mà sản phẩm nhận"})
    if req_tsbd == "dat_nong_nghiep" and (
        loai_tsbd not in _AGRI_COLLATERAL_TYPES or gia_tri_tsbd <= 0
    ):
        failures.append({"rule": "A8", "reason": "Thiếu tài sản nông nghiệp phù hợp"})

    # Condition 10: P-VPB-REV special rule (checked independently of A9 per BRD §2.10)
    if prod_id == "P-VPB-REV":
        has_asset_for_rev = (loai_tsbd in _INV_OR_HARD_COLLATERAL_TYPES) and gia_tri_tsbd > 0
        has_unsecured_rev = cic == 1 and rev >= PVPB_REV_UNSECURED_MIN_REV_VND
        if not (has_asset_for_rev or has_unsecured_rev):
            failures.append(
                {
                    "rule": "A10",
                    "reason": "Chưa đủ điều kiện tín chấp hoặc chưa có tài sản cho vay tuần hoàn",
                }
            )

    # Condition 9: Matching funding source (R-09)
    nguon = str(prod["nguon_tai_san"])
    ecom_pending = as_int(case_row["doanh_thu_san_cho_ve_vnd"])
    export_val = as_int(
        case_row["chung_tu_xac_nhan_vnd"]
        if "chung_tu_xac_nhan_vnd" in case_row
        else case_row["chung_tu_xuat_vnd"]
    )
    if nguon == "han_muc_hien_huu":
        if as_int(case_row["han_muc_chua_dung_vnd"]) <= 0:
            failures.append({"rule": "A9", "reason": "Không có nguồn tài trợ phù hợp với sản phẩm"})
    elif nguon == "khoan_phai_thu":
        if as_int(case_row["cong_no_xac_nhan_vnd"]) <= 0:
            failures.append({"rule": "A9", "reason": "Không có nguồn tài trợ phù hợp với sản phẩm"})
    elif nguon == "don_hang":
        if as_int(case_row["chi_phi_don_hang_vnd"]) <= 0:
            failures.append({"rule": "A9", "reason": "Không có nguồn tài trợ phù hợp với sản phẩm"})
    elif nguon == "chuoi_cung_ung":
        if (
            as_int(case_row["cong_no_xac_nhan_vnd"]) <= 0
            and as_int(case_row["chi_phi_don_hang_vnd"]) <= 0
        ):
            failures.append({"rule": "A9", "reason": "Không có nguồn tài trợ phù hợp với sản phẩm"})
    elif nguon == "chung_tu_xuat":
        if as_int(case_row["co_bo_chung_tu_xuat"]) == 0 or export_val <= 0:
            failures.append({"rule": "A9", "reason": "Không có nguồn tài trợ phù hợp với sản phẩm"})
    elif nguon == "san_tmdt":
        if ecom_pending <= 0:
            failures.append({"rule": "A9", "reason": "Không có nguồn tài trợ phù hợp với sản phẩm"})
    elif nguon == "tin_chap":
        if ecom_pending > 0:
            failures.append(
                {
                    "rule": "A9",
                    "reason": "Đang có doanh thu sàn chờ về nên không xét kênh tín chấp chung",
                }
            )
    elif nguon in ("tsbd_cung", "hang_ton_hoac_tsbd", "nong_san") and gia_tri_tsbd <= 0:
        failures.append({"rule": "A9", "reason": "Không có nguồn tài trợ phù hợp với sản phẩm"})

    reasons = [f["reason"] for f in failures]
    return len(failures) == 0, reasons, failures


def check_appendix_a_eligibility(
    case_row: Mapping[str, Any], prod: Mapping[str, Any]
) -> tuple[bool, str]:
    """Evaluate the 10 binding Appendix A eligibility rules (R-06 / 684-684)."""
    ok, reasons, _ = evaluate_appendix_a_all(case_row, prod)
    return ok, (reasons[0] if reasons else "Đạt điều kiện hồ sơ")


def _get_funding_pool_info(
    case: Mapping[str, Any], prod: Mapping[str, Any]
) -> tuple[str | None, int, float]:
    """Return (shared_pool_key, underlying_pool_vnd, advance_rate) for R-18 MILP caps."""
    prod_id = str(prod["ma_san_pham"])
    nguon = str(prod["nguon_tai_san"])
    adv = max(0.01, as_float(prod["ty_le_ung_truoc"]))

    if nguon == "han_muc_hien_huu":
        return "pool_existing_limit", as_int(case["han_muc_chua_dung_vnd"]), adv
    if nguon == "khoan_phai_thu":
        return "pool_ar", as_int(case["cong_no_xac_nhan_vnd"]), adv
    if nguon == "don_hang":
        return "pool_order", as_int(case["chi_phi_don_hang_vnd"]), adv
    if nguon == "chuoi_cung_ung":
        ar_val = as_int(case["cong_no_xac_nhan_vnd"])
        ord_val = as_int(case["chi_phi_don_hang_vnd"])
        if ar_val >= ord_val:
            return "pool_ar", ar_val, adv
        return "pool_order", ord_val, adv
    if nguon == "chung_tu_xuat":
        return "pool_export", as_int(case["chung_tu_xuat_vnd"]), adv
    if nguon == "san_tmdt":
        return "pool_ecom", as_int(case["doanh_thu_san_cho_ve_vnd"]), adv
    if nguon in ("tsbd_cung", "hang_ton_hoac_tsbd", "nong_san"):
        return "pool_collateral", as_int(case["gia_tri_tsbd_vnd"]), adv
    if prod_id == "P-VPB-REV" or nguon == "tin_chap_co_dieu_kien":
        loai_tsbd = str(case["loai_tsbd"])
        gia_tri = as_int(case["gia_tri_tsbd_vnd"])
        if loai_tsbd in _INV_OR_HARD_COLLATERAL_TYPES and gia_tri > 0:
            return "pool_collateral", gia_tri, adv
        return None, 0, adv
    return None, 0, adv


def compute_max_capacity(case: Mapping[str, Any], prod: Mapping[str, Any]) -> int:
    """Compute maximum admissible facility amount in VND (R-09, R-10)."""
    prod_id = str(prod["ma_san_pham"])
    nguon = str(prod["nguon_tai_san"])
    adv = as_float(prod["ty_le_ung_truoc"])
    prod_cap = as_int(prod["han_muc_toi_da_vnd"])

    if nguon == "han_muc_hien_huu":
        raw_cap = int(as_int(case["han_muc_chua_dung_vnd"]) * adv)
        return min(raw_cap, prod_cap) if prod_cap > 0 else raw_cap

    pool_key, base, _ = _get_funding_pool_info(case, prod)
    if prod_id == "P-VPB-REV" or nguon == "tin_chap_co_dieu_kien":
        if pool_key == "pool_collateral":
            cap = int(base * adv)
            return min(cap, prod_cap) if prod_cap > 0 else cap
        cap = PVPB_REV_UNSECURED_CAP_VND
        return min(cap, prod_cap) if prod_cap > 0 else cap

    if pool_key is None:
        # Unsecured (`tin_chap`) bounded by product cap
        return prod_cap

    raw_cap = int(base * adv)
    return min(raw_cap, prod_cap) if prod_cap > 0 else raw_cap


def _quantize_rate(val: Decimal | float) -> float:
    d = val if isinstance(val, Decimal) else Decimal(str(val))
    quant = Decimal("1e-" + str(RATE_ROUND_DECIMALS))
    return float(d.quantize(quant, rounding=ROUND_HALF_UP))


def compute_illustrative_rate(case: Mapping[str, Any], prod: Mapping[str, Any]) -> float:
    """Compute risk-based illustrative annual rate rounded half-up to 4 decimals (R-14)."""
    prod_id = str(prod["ma_san_pham"])
    existing_rate = as_float(case.get("lai_suat_han_muc_hien_huu"))
    if prod_id in ("P-EXIST", "P-VPB-LIMIT") and existing_rate > 0:
        return _quantize_rate(existing_rate)

    r_min = Decimal(str(prod["lai_suat_nam_toi_thieu"]))
    r_max = Decimal(str(prod["lai_suat_nam_toi_da"]))
    if r_max <= r_min:
        return _quantize_rate(r_min)

    cic = as_int(case["nhom_no_cic"])
    years = as_int(case["so_nam_hoat_dong"])
    coeff = Decimal(str(CIC_RATE_COEFF.get(cic, 1.0)))
    if years < YOUNG_FIRM_YEARS:
        coeff = min(Decimal("1.0"), coeff + Decimal(str(YOUNG_FIRM_COEFF_ADD)))
    return _quantize_rate(r_min + coeff * (r_max - r_min))


def compute_repayment_target(
    case: Mapping[str, Any],
    cf: Mapping[str, Any],
    ar_rows: list[dict[str, Any]],
) -> tuple[str, str]:
    """Resolve dated repayment target (named invoice, order, or recovery week) for R-12."""
    need_date_str = str(
        cf.get("need_date") or case.get("reference_date") or REFERENCE_DATE_DEFAULT
    )
    points: list[dict[str, Any]] = cf["points"]
    rec_week = cf.get("recovery_week")

    repayment_date_str = str(points[-1]["ngay_ket_thuc"]) if points else need_date_str
    repayment_source = "Doanh thu quay vòng đến cuối kỳ dự báo 26 tuần."

    if rec_week is not None:
        rec_row = next((p for p in points if int(p["tuan"]) == int(rec_week)), None)
        if rec_row is not None:
            w_start = str(rec_row["ngay_bat_dau"])
            w_end = str(rec_row["ngay_ket_thuc"])
            repayment_date_str = w_end
            repayment_source = (
                f"Dòng tiền kinh doanh quay vòng hồi phục vượt đệm an toàn tại tuần {rec_week} ({w_end})."
            )
            matching_ars = [
                a
                for a in ar_rows
                if w_start <= str(a.get("ngay_thu_du_kien", "")) <= w_end
                and as_int(a.get("con_lai_vnd")) > 0
            ]
            if matching_ars:
                matching_ars.sort(
                    key=lambda a: (as_int(a.get("xac_nhan_cong_no")), as_int(a.get("con_lai_vnd"))),
                    reverse=True,
                )
                best_ar = matching_ars[0]
                repayment_date_str = str(best_ar["ngay_thu_du_kien"])
                repayment_source = (
                    f"Thu hồi hóa đơn {best_ar['invoice_id']} "
                    f"({as_int(best_ar['con_lai_vnd']):,} VND, dự kiến thu {repayment_date_str}, tuần {rec_week})."
                )
    return repayment_date_str, repayment_source


def compute_days_of_use(
    case: Mapping[str, Any],
    cf: Mapping[str, Any],
    ar_rows: list[dict[str, Any]],
) -> tuple[int, str, str]:
    """Compute baseline priced days of use (min 7d) and repayment source (R-12)."""
    need_date_str = str(
        cf.get("need_date") or case.get("reference_date") or REFERENCE_DATE_DEFAULT
    )
    need_d = date.fromisoformat(need_date_str)
    repayment_date_str, repayment_source = compute_repayment_target(case, cf, ar_rows)
    rep_d = date.fromisoformat(repayment_date_str)
    days = max(MIN_DAYS_OF_USE, (rep_d - need_d).days)
    return days, repayment_date_str, repayment_source


def compute_financing_cost_breakdown(
    amount_vnd: int, rate: float, days_of_use: int, fee_pct: float
) -> dict[str, Any]:
    """Compute separate half-up VND interest & fee components plus raw provenance (R-15 / AC-04-05a)."""
    if amount_vnd <= 0:
        return {"interest_vnd": 0, "fee_vnd": 0, "total_cost_vnd": 0, "raw_cost_vnd": 0.0}
    amt_d = Decimal(amount_vnd)
    raw_i = amt_d * Decimal(str(rate)) * Decimal(days_of_use) / Decimal(365)
    raw_f = amt_d * Decimal(str(fee_pct))
    i_vnd = round_half_up_int(raw_i)
    f_vnd = round_half_up_int(raw_f)
    return {
        "interest_vnd": i_vnd,
        "fee_vnd": f_vnd,
        "total_cost_vnd": i_vnd + f_vnd,
        "raw_cost_vnd": float(raw_i + raw_f),
    }


def compute_financing_cost(amount_vnd: int, rate: float, days_of_use: int, fee_pct: float) -> int:
    """Compute total interest + origination fee using separate half-up VND rounding (R-15)."""
    return int(
        compute_financing_cost_breakdown(amount_vnd, rate, days_of_use, fee_pct)["total_cost_vnd"]
    )


def score_eligible_product(
    case: Mapping[str, Any],
    prod: Mapping[str, Any],
    *,
    need_vnd: int,
    days_of_use: int,
    days_until_need: int | None,
    need_date_str: str | None = None,
    repayment_date_str: str | None = None,
    first_below_buffer_week: int | None = None,
    critical_bill_within_4d: bool = False,
) -> dict[str, Any]:
    """Score an eligible product using exact R-11/R-12/R-13/R-15/R-16/R-17 rules."""
    max_cap = compute_max_capacity(case, prod)
    limit_vnd = min(need_vnd, max_cap) if need_vnd > 0 and max_cap > 0 else 0
    rate = compute_illustrative_rate(case, prod)
    fee_pct = as_float(prod["phi_khoan_vay_pct"])
    disb_days = as_int(prod["so_ngay_giai_ngan"])
    max_tenor = max(1, as_int(prod["ky_han_toi_da_ngay"]))

    # R-12: s = max(need_date, earliest_feasible_draw); u = r - s; d = max(7, u) after valid chronology
    invalid_chronology = False
    actual_usage_days = days_of_use
    if need_date_str and repayment_date_str:
        try:
            ref_d = date.fromisoformat(str(case.get("reference_date") or REFERENCE_DATE_DEFAULT))
            need_d = date.fromisoformat(need_date_str)
            rep_d = date.fromisoformat(repayment_date_str)
            earliest_draw_d = ref_d + timedelta(days=disb_days)
            start_d = max(need_d, earliest_draw_d)
            actual_usage_days = (rep_d - start_d).days
            if actual_usage_days <= 0:
                invalid_chronology = True
        except ValueError:
            invalid_chronology = True

    priced_days = max(MIN_DAYS_OF_USE, actual_usage_days) if not invalid_chronology else 0
    cost_bd = compute_financing_cost_breakdown(limit_vnd, rate, priced_days, fee_pct)
    cost_vnd = int(cost_bd["total_cost_vnd"])

    below_min_facility = need_vnd >= MIN_FACILITY_VND and limit_vnd < MIN_FACILITY_VND
    tenor_ratio = (actual_usage_days / max_tenor) if not invalid_chronology else 0.0
    excluded_by_tenor = (not invalid_chronology) and (tenor_ratio > TENOR_EXCLUDE_RATIO)
    tenor_penalty = (
        TENOR_PENALTY_PTS
        if (not invalid_chronology and not excluded_by_tenor and tenor_ratio > TENOR_PENALTY_RATIO)
        else 0.0
    )
    viable = (
        need_vnd > 0
        and limit_vnd > 0
        and not invalid_chronology
        and not below_min_facility
        and not excluded_by_tenor
    )

    cov_ratio = min(1.0, limit_vnd / max(1, need_vnd))
    cost_ratio = cost_vnd / max(1, limit_vnd) if limit_vnd > 0 else 1.0
    cost_score = float(np.clip((COST_SCORE_CEILING_RATIO - cost_ratio) / COST_SCORE_CEILING_RATIO, 0.0, 1.0))

    # R-17 Timing component: cap W1 days at 4 only for timing, then add owner bridge days
    eff_days = days_until_need
    if first_below_buffer_week == 1 and eff_days is not None:
        eff_days = min(eff_days, W1_TIMING_CAP_DAYS)
    bridge_days = as_int(case.get("so_ngay_co_the_tu_xoay"))
    timing_score = (
        1.0
        if (eff_days is None or disb_days <= eff_days + bridge_days)
        else LATE_DISBURSEMENT_TIMING_SCORE
    )

    if tenor_ratio <= 1.0:
        tenor_score = 1.0
    elif tenor_ratio <= TENOR_EXCLUDE_RATIO:
        tenor_score = max(0.0, (TENOR_EXCLUDE_RATIO - tenor_ratio) / (TENOR_EXCLUDE_RATIO - 1.0))
    else:
        tenor_score = 0.0

    # R-16 Urgent Mode requires an evidenced critical bill within 4 uncapped days and 0 owner bridge
    is_urgent = bool(critical_bill_within_4d) and bridge_days == 0
    weights = SCORING_WEIGHTS_URGENT if is_urgent else SCORING_WEIGHTS_NORMAL
    raw_score = 100.0 * (
        weights["coverage"] * cov_ratio
        + weights["cost"] * cost_score
        + weights["timing"] * timing_score
        + weights["tenor"] * tenor_score
    )
    # D04 §VI / AC-04-05a: retain potentially negative penalized score without clamping; rank by exact internal score
    exact_score = raw_score - tenor_penalty
    final_score = round(exact_score, 2)

    prod_id = str(prod["ma_san_pham"])
    # R-07: P-EXIST provider is the customer's main bank
    effective_provider = (
        str(case["ngan_hang_chinh"]) if prod_id == "P-EXIST" else str(prod["nha_cung_cap"])
    )

    pool_key, pool_base_vnd, adv_rate = _get_funding_pool_info(case, prod)
    return {
        "product": prod,
        "product_id": prod_id,
        "provider": effective_provider,
        "product_name": str(prod["ten_san_pham"]),
        "max_capacity_vnd": max_cap,
        "limit_vnd": limit_vnd,
        "rate": rate,
        "interest_rate_pct": round(rate * 100.0, 2),
        "fee_pct": fee_pct,
        "cost_vnd": cost_vnd,
        "raw_cost_vnd": cost_bd["raw_cost_vnd"],
        "interest_vnd": cost_bd["interest_vnd"],
        "fee_vnd": cost_bd["fee_vnd"],
        "actual_usage_days": actual_usage_days,
        "priced_days": priced_days,
        "disbursement_days": disb_days,
        "coverage_ratio": cov_ratio,
        "coverage_pct": round(cov_ratio * 100.0, 2),
        "invalid_chronology": invalid_chronology,
        "below_min_facility": below_min_facility,
        "excluded_by_tenor": excluded_by_tenor,
        "viable": viable,
        "exact_score": exact_score,
        "score": final_score,
        "is_urgent_mode": is_urgent,
        "pool_key": pool_key,
        "pool_base_vnd": pool_base_vnd,
        "advance_rate": adv_rate,
    }


def optimize_blended_plan_milp(
    need_vnd: int,
    candidates: list[dict[str, Any]],
    *,
    days_of_use: int,
    max_facilities: int = MAX_BLENDED_FACILITIES,
) -> dict[str, Any]:
    """Solve optimal <= 2-facility residual stacking via SciPy MILP (R-18)."""
    eligible = [
        c
        for c in candidates
        if not c["excluded_by_tenor"] and c["max_capacity_vnd"] >= min(MIN_FACILITY_VND, need_vnd)
    ]
    if need_vnd <= 0 or not eligible:
        return {
            "is_blended": False,
            "facilities": [],
            "owner_equity_contribution_vnd": max(0, need_vnd),
            "total_covered_vnd": 0,
            "estimated_interest_cost_vnd": 0,
            "solver_status": "no_eligible_candidates",
        }

    # R-18 single-facility preference: if top-ranked single option covers >= 100% of need,
    # avoid unnecessary second-facility origination & document overhead.
    eligible_sorted = sorted(
        eligible,
        key=lambda c: (-c.get("exact_score", c["score"]), c["cost_vnd"], c["disbursement_days"], c["product_id"]),
    )
    top = eligible_sorted[0]
    if top["max_capacity_vnd"] >= need_vnd:
        amount = need_vnd
        cost = compute_financing_cost(amount, top["rate"], days_of_use, top["fee_pct"])
        return {
            "is_blended": False,
            "facilities": [
                {
                    "product_id": top["product_id"],
                    "provider": top["provider"],
                    "amount_vnd": amount,
                    "share_pct": 100.0,
                    "cost_vnd": cost,
                }
            ],
            "owner_equity_contribution_vnd": 0,
            "total_covered_vnd": amount,
            "estimated_interest_cost_vnd": cost,
            "solver_status": "single_full_coverage",
        }

    n = len(eligible_sorted)
    need_m = need_vnd / 1_000_000.0

    # Variables: [x_0..x_{n-1} (million VND), y_0..y_{n-1} (binary), u (uncovered million VND)]
    total_vars = 2 * n + 1
    c_obj = np.zeros(total_vars, dtype=np.float64)
    lb = np.zeros(total_vars, dtype=np.float64)
    ub = np.zeros(total_vars, dtype=np.float64)
    integrality = np.zeros(total_vars, dtype=int)

    for i, cand in enumerate(eligible_sorted):
        cand_days = int(cand.get("priced_days") or days_of_use)
        cap_m = min(need_m, cand["max_capacity_vnd"] / 1_000_000.0)
        unit_cost_m = (cand["rate"] * cand_days / 365.0 + cand["fee_pct"]) * 1_000_000.0
        c_obj[i] = unit_cost_m + 1e-3 * cand["disbursement_days"]
        lb[i] = 0.0
        ub[i] = cap_m

        y_idx = n + i
        c_obj[y_idx] = 5_000.0  # tiny split penalty to prefer fewer facilities on ties
        lb[y_idx] = 0.0
        ub[y_idx] = 1.0
        integrality[y_idx] = 1

    u_idx = 2 * n
    c_obj[u_idx] = 1e9  # maximize gap coverage before cost minimization
    lb[u_idx] = 0.0
    ub[u_idx] = need_m

    rows_a: list[np.ndarray] = []
    rows_lb: list[float] = []
    rows_ub: list[float] = []

    # Constraint 1: sum(x_i) + u == need_m
    eq_row = np.zeros(total_vars, dtype=np.float64)
    eq_row[:n] = 1.0
    eq_row[u_idx] = 1.0
    rows_a.append(eq_row)
    rows_lb.append(need_m)
    rows_ub.append(need_m)

    # Constraint 2: sum(y_i) <= max_facilities
    card_row = np.zeros(total_vars, dtype=np.float64)
    card_row[n : 2 * n] = 1.0
    rows_a.append(card_row)
    rows_lb.append(-np.inf)
    rows_ub.append(float(max_facilities))

    # Constraint 3 & 4: min_draw_m * y_i <= x_i <= cap_m_i * y_i
    min_draw_m = min(MIN_FACILITY_VND / 1_000_000.0, need_m)
    for i, cand in enumerate(eligible_sorted):
        cap_m = min(need_m, cand["max_capacity_vnd"] / 1_000_000.0)
        up_row = np.zeros(total_vars, dtype=np.float64)
        up_row[i] = 1.0
        up_row[n + i] = -cap_m
        rows_a.append(up_row)
        rows_lb.append(-np.inf)
        rows_ub.append(0.0)

        lo_row = np.zeros(total_vars, dtype=np.float64)
        lo_row[i] = 1.0
        lo_row[n + i] = -min(min_draw_m, cap_m)
        rows_a.append(lo_row)
        rows_lb.append(0.0)
        rows_ub.append(np.inf)

    # Constraint 5 (R-18 shared borrowing base): prevent double-financing > 100% of one pool
    pool_groups: dict[str, tuple[int, list[int]]] = {}
    for i, cand in enumerate(eligible_sorted):
        p_key = cand.get("pool_key")
        p_base = int(cand.get("pool_base_vnd") or 0)
        if p_key and p_base > 0:
            if p_key not in pool_groups:
                pool_groups[p_key] = (p_base, [])
            pool_groups[p_key][1].append(i)

    for p_base, idxs in pool_groups.values():
        if len(idxs) >= 2:
            pool_row = np.zeros(total_vars, dtype=np.float64)
            for idx in idxs:
                adv_r = max(0.01, float(eligible_sorted[idx].get("advance_rate") or 1.0))
                pool_row[idx] = 1.0 / adv_r
            rows_a.append(pool_row)
            rows_lb.append(-np.inf)
            rows_ub.append(p_base / 1_000_000.0)

    res = milp(
        c=c_obj,
        integrality=integrality,
        bounds=Bounds(lb=lb, ub=ub),
        constraints=LinearConstraint(np.vstack(rows_a), rows_lb, rows_ub),
    )

    facilities: list[dict[str, Any]] = []
    if res.success and res.x is not None:
        raw_amounts = [round(res.x[i] * 1_000_000) for i in range(n)]
        chosen = [(eligible_sorted[i], amt) for i, amt in enumerate(raw_amounts) if amt > 0]
        chosen.sort(key=lambda pair: pair[1], reverse=True)
        running_total = 0
        for idx, (cand, amt) in enumerate(chosen):
            if idx == len(chosen) - 1:
                amt = min(amt, max(0, need_vnd - running_total))
            running_total += amt
            cand_days = int(cand.get("priced_days") or days_of_use)
            cost = compute_financing_cost(amt, cand["rate"], cand_days, cand["fee_pct"])
            facilities.append(
                {
                    "product_id": cand["product_id"],
                    "provider": cand["provider"],
                    "amount_vnd": amt,
                    "share_pct": round(amt / max(1, need_vnd) * 100.0, 2),
                    "cost_vnd": cost,
                }
            )

    total_covered = sum(f["amount_vnd"] for f in facilities)
    total_cost = sum(f["cost_vnd"] for f in facilities)
    owner_eq = max(0, need_vnd - total_covered)
    return {
        "is_blended": len(facilities) >= 2,
        "facilities": facilities,
        "owner_equity_contribution_vnd": owner_eq,
        "total_covered_vnd": total_covered,
        "estimated_interest_cost_vnd": total_cost,
        "solver_status": "milp_optimal" if res.success else "milp_fallback",
    }


def _to_product_option(
    scored: dict[str, Any],
    *,
    eligible: bool = True,
    rejection_reasons: list[str] | None = None,
    break_even_rate_pct: float | None = None,
    notes: str = "",
) -> ProductOption:
    return ProductOption(
        product_id=scored["product_id"],
        provider=scored["provider"],
        product_name=scored["product_name"],
        eligible=eligible,
        recommended_limit_vnd=scored["limit_vnd"] if eligible else 0,
        interest_rate_pct=scored["interest_rate_pct"],
        break_even_rate_pct=break_even_rate_pct,
        disbursement_days=scored["disbursement_days"],
        coverage_pct=scored["coverage_pct"] if eligible else 0.0,
        rejection_reasons=rejection_reasons or [],
        notes=notes,
    )


def _compute_vpbank_alternative(
    case: Mapping[str, Any],
    primary: dict[str, Any] | None,
    scored_eligible: list[dict[str, Any]],
    days_of_use: int,
) -> ProductOption | None:
    if str(case["pham_vi_tu_van"]) != "thi_truong" or primary is None:
        return None
    if primary["provider"] == "VPBank":
        return None

    vpb_cands = [
        c
        for c in scored_eligible
        if c["provider"] == "VPBank" and not c["excluded_by_tenor"] and c["limit_vnd"] > 0
    ]
    if not vpb_cands:
        return None

    vpb = min(vpb_cands, key=lambda c: (-c["coverage_pct"], -c["score"], c["cost_vnd"]))
    be_rate = (
        primary["cost_vnd"] / max(1, primary["limit_vnd"]) - vpb["fee_pct"]
    ) * 365.0 / max(1, vpb.get("priced_days") or days_of_use)
    be_pct = round(max(0.0, be_rate * 100.0), 2)
    speed_delta = primary["disbursement_days"] - vpb["disbursement_days"]
    speed_note = (
        f"Giải ngân nhanh hơn {speed_delta} ngày; "
        if speed_delta > 0
        else ""
    )
    return _to_product_option(
        vpb,
        break_even_rate_pct=be_pct,
        notes=f"{speed_note}mức lãi suất hòa vốn cạnh tranh (nội bộ RM): ≤ {be_pct:.2f}%/năm.",
    )


def _build_merged_checklist(
    case: Mapping[str, Any],
    credit_file_items: list[dict[str, Any]],
    primary_id: str,
    secondary_id: str | None,
    is_hkd: bool,
) -> list[ChecklistItem]:
    items: list[ChecklistItem] = []
    seen_codes: set[str] = set()
    has_cic_c2 = False

    for raw in credit_file_items:
        code = f"DOC-{str(raw['ma_ho_so']).upper()}"
        status = "available" if raw.get("trang_thai") == "co_san" else "missing"
        if raw.get("ma_ho_so") == "uy_quyen_cic":
            code = "DOC-CIC-C2"
            has_cic_c2 = True
        seen_codes.add(code)
        items.append(
            ChecklistItem(
                item_code=code,
                title_vi=str(raw["ten_ho_so"]),
                source_product_id=primary_id,
                mandatory=True,
                status=status,
            )
        )

    if not has_cic_c2:
        items.append(
            ChecklistItem(
                item_code="DOC-CIC-C2",
                title_vi="Giấy ủy quyền tra cứu CIC hợp pháp (Gate C2)",
                source_product_id=primary_id,
                mandatory=True,
                status="missing",
            )
        )

    if "DOC-UOF-SHORT" not in seen_codes:
        uof_title = (
            "Dự thảo Phương án sử dụng vốn & nguồn trả nợ "
            "(Điều 102(1) Luật TCTD 32/2024; không miễn trừ theo TT 29/2026)"
            if is_hkd
            else "Dự thảo Phương án sử dụng vốn & nguồn trả nợ (Điều 102(1) Luật TCTD 32/2024)"
        )
        items.append(
            ChecklistItem(
                item_code="DOC-UOF-SHORT",
                title_vi=uof_title,
                source_product_id=primary_id,
                mandatory=True,
                status="missing",
            )
        )

    if secondary_id:
        items.append(
            ChecklistItem(
                item_code="DOC-STACK-CAP",
                title_vi=(
                    f"Đối soát trần tổng dư nợ hợp nhất khi ghép 2 kênh "
                    f"({primary_id} + {secondary_id}, R-18/BR-13)"
                ),
                source_product_id=secondary_id,
                mandatory=True,
                status="conditional",
            )
        )

    return items


def _compute_non_credit_levers(
    case: Mapping[str, Any], ar_rows: list[dict[str, Any]], ap_rows: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Quantify non-credit cash relief levers (R-21)."""
    levers: list[dict[str, Any]] = []
    confirmed_ar = as_int(case.get("cong_no_xac_nhan_vnd"))
    if confirmed_ar > 0:
        disc_cost = round(confirmed_ar * NON_CREDIT_EARLY_PAY_DISCOUNT)
        levers.append(
            {
                "lever": "early_collection_discount",
                "relief_vnd": confirmed_ar - disc_cost,
                "cost_vnd": disc_cost,
                "note": (
                    f"Đàm phán thu sớm công nợ xác nhận với chiết khấu 1,5% "
                    f"(chi phí {disc_cost:,} VND — cần đối tác đồng ý)."
                ),
            }
        )
    ar_overdue = as_int(case.get("ar_overdue_vnd"))
    if ar_overdue > 0:
        levers.append(
            {
                "lever": "overdue_ar_recovery",
                "relief_vnd": ar_overdue,
                "cost_vnd": 0,
                "note": (
                    f"Đôn đốc thu hồi {ar_overdue:,} VND công nợ quá hạn "
                    "(cần đối tác thanh toán)."
                ),
            }
        )
    if ap_rows:
        top_ap = as_int(ap_rows[0].get("con_lai_vnd"))
        if top_ap > 0:
            levers.append(
                {
                    "lever": "supplier_extension_15_30d",
                    "relief_vnd": top_ap,
                    "cost_vnd": 0,
                    "note": (
                        f"Xin giãn hạn +15/+30 ngày hóa đơn {ap_rows[0].get('bill_id', 'NCC')} "
                        f"({top_ap:,} VND — cần nhà cung cấp đồng ý)."
                    ),
                }
            )
    return levers


def evaluate_decision(
    bundle: dict[str, Any],
    cf: dict[str, Any],
    wc: dict[str, Any],
    products: list[dict[str, Any]],
    *,
    confirmed_non_credit_relief: bool = False,
    base_need_vnd: int | None = None,
) -> dict[str, Any]:
    """Run full Appendix A screening, tiered R-18 stacking, R-19/R-19b, and compliance drafting."""
    case = bundle["case"]
    need_vnd = int(cf["need_with_buffer_26w_vnd"])
    opex_month = as_int(case["chi_phi_van_hanh_thang_vnd"])
    gm = as_float(case["loi_nhuan_gop_pct"])
    opex_ratio = as_float(case["chi_phi_van_hanh_tren_doanh_thu"])
    is_hkd = str(case["loai_hinh"]) == "Hộ kinh doanh"

    days_of_use, repayment_date_str, repayment_source = compute_days_of_use(
        case, cf, bundle.get("ar_rows", [])
    )
    days_until_need = cf.get("days_until_need_date")
    need_date_str = cf.get("need_date")
    first_below_buffer_week = cf.get("first_below_buffer_week")
    critical_bill_within_4d = bool(cf.get("critical_bill_within_4d"))

    scored_eligible: list[dict[str, Any]] = []
    rejected_options: list[ProductOption] = []

    for prod in products:
        ok, reasons, _ = evaluate_appendix_a_all(case, prod)
        if not ok:
            rate = compute_illustrative_rate(case, prod)
            rejected_options.append(
                ProductOption(
                    product_id=str(prod["ma_san_pham"]),
                    provider=(
                        str(case["ngan_hang_chinh"])
                        if prod["ma_san_pham"] == "P-EXIST"
                        else str(prod["nha_cung_cap"])
                    ),
                    product_name=str(prod["ten_san_pham"]),
                    eligible=False,
                    recommended_limit_vnd=0,
                    interest_rate_pct=round(rate * 100.0, 2),
                    disbursement_days=as_int(prod["so_ngay_giai_ngan"]),
                    coverage_pct=0.0,
                    rejection_reasons=reasons,
                )
            )
            continue

        scored = score_eligible_product(
            case,
            prod,
            need_vnd=need_vnd,
            days_of_use=days_of_use,
            days_until_need=days_until_need,
            need_date_str=need_date_str,
            repayment_date_str=repayment_date_str,
            first_below_buffer_week=first_below_buffer_week,
            critical_bill_within_4d=critical_bill_within_4d,
        )
        if need_vnd > 0 and scored["invalid_chronology"]:
            rejected_options.append(
                _to_product_option(
                    scored,
                    eligible=False,
                    rejection_reasons=[
                        "Ngày trả nợ dự kiến không sau ngày giải ngân khả dụng (R-12)."
                    ],
                )
            )
            continue
        if scored["excluded_by_tenor"]:
            rejected_options.append(
                _to_product_option(
                    scored,
                    eligible=False,
                    rejection_reasons=[
                        f"Thời gian sử dụng {scored['actual_usage_days']} ngày vượt 1,5x kỳ hạn tối đa (R-13)."
                    ],
                )
            )
            continue
        if scored["below_min_facility"]:
            rejected_options.append(
                _to_product_option(
                    scored,
                    eligible=False,
                    rejection_reasons=[
                        f"Hạn mức khả dụng {scored['limit_vnd']:,} VND dưới ngưỡng tối thiểu 50,000,000 VND (R-11)."
                    ],
                )
            )
            continue
        scored_eligible.append(scored)

    scored_eligible.sort(
        key=lambda c: (-c["exact_score"], c["cost_vnd"], c["disbursement_days"], c["product_id"])
    )
    eligible_options = [_to_product_option(c, eligible=True) for c in scored_eligible]

    non_credit_levers = _compute_non_credit_levers(
        case, bundle.get("ar_rows", []), bundle.get("ap_rows", [])
    )

    structural_loss = (
        Decimal(str(opex_ratio)) - Decimal(str(gm))
    ) > Decimal(str(STRUCTURAL_MARGIN_GAP_MIN)) and need_vnd > opex_month
    r19b_flag = False
    r19b_note: str | None = None
    if_borrowed_trace: dict[str, Any] | None = None

    # Ordered decision branches (BF-06 / D04 §VI: exactly 7 official outcomes)
    if need_vnd == 0:
        if confirmed_non_credit_relief and (base_need_vnd or 0) > 0:
            rec_type = RecommendationTypeEnum.NON_CREDIT
            headline = "Đã xử lý toàn bộ thiếu hụt bằng giải pháp phi tín dụng được xác nhận"
            rationale = (
                f"Nhu cầu gốc {base_need_vnd:,} VND đã được đưa về 0 VND qua phương án phi tín dụng "
                "hoặc vốn chủ sở hữu đã xác nhận; không cần vay mới."
            )
        else:
            rec_type = RecommendationTypeEnum.NO_NEED
            headline = "Chưa phát sinh thiếu hụt dòng tiền dưới đệm an toàn trong 26 tuần"
            rationale = (
                "Số dư dự báo 26 tuần luôn duy trì trên mức đệm an toàn; không cần cấp hạn mức tín dụng mới."
            )
        primary_opt = None
        secondary_opt = None
        vpb_alt = None
        blended = BlendedFacilityPlan(is_blended=False)
        checklist: list[ChecklistItem] = []
        use_of_funds = "Không đề xuất giải ngân mới."
        net_benefit_vnd = 0
        primary_disb_days = None
        secondary_disb_days = None

    elif structural_loss:
        # R-19: Structural-Loss Override (applies even if need < 50M)
        rec_type = RecommendationTypeEnum.DO_NOT_BORROW_STRUCTURAL
        headline = "Khuyến nghị KHÔNG VAY — Lỗ cấu trúc vận hành (R-19)"
        rationale = (
            f"Biên lợi nhuận gộp {gm * 100:.2f}% thấp hơn tỷ lệ chi phí vận hành {opex_ratio * 100:.2f}% "
            f"(âm {(opex_ratio - gm) * 100:.2f} điểm %) và nhu cầu vốn {need_vnd:,} VND vượt quá 1 tháng OpEx "
            f"({opex_month:,} VND). Vay vốn lưu động lúc này không tạo nguồn trả nợ bền vững."
        )
        primary_opt = None
        secondary_opt = None
        vpb_alt = None
        blended = BlendedFacilityPlan(is_blended=False)
        checklist = []
        repayment_source = (
            "Chưa có nguồn trả nợ tự thanh toán; cần tái cấu trúc đơn giá / cắt giảm chi phí vận hành."
        )
        use_of_funds = "Không đề xuất giải ngân mới theo nguyên tắc bảo vệ khách hàng (R-19)."
        net_benefit_vnd = 0
        primary_disb_days = None
        secondary_disb_days = None
        if scored_eligible:
            hypo = scored_eligible[0]
            w26_base = int(cf["points"][-1]["so_du_cuoi_vnd"]) if cf["points"] else int(cf["min_26w_bal_vnd"])
            if_borrowed_trace = {
                "product_id": hypo["product_id"],
                "days_of_use": hypo["priced_days"],
                "cost_vnd": hypo["cost_vnd"],
                "w26_balance_without_loan_vnd": w26_base,
                "w26_balance_if_borrowed_vnd": w26_base - hypo["cost_vnd"],
            }

    elif need_vnd < MIN_FACILITY_VND:
        rec_type = RecommendationTypeEnum.NON_CREDIT
        headline = (
            f"Ưu tiên giải pháp phi tín dụng cho thiếu hụt nhỏ {need_vnd:,} VND (< 50 triệu, R-11)"
        )
        rationale = (
            f"Khoản thiếu hụt {need_vnd:,} VND dưới ngưỡng 50 triệu VND không hiệu quả về chi phí khởi tạo hồ sơ vay; "
            "khuyến nghị sử dụng nguồn tự xoay hoặc điều chỉnh lịch chi (khoản chưa phủ giữ nguyên minh bạch)."
        )
        primary_opt = None
        secondary_opt = None
        vpb_alt = None
        blended = BlendedFacilityPlan(
            is_blended=False,
            owner_equity_contribution_vnd=need_vnd,
        )
        checklist = []
        use_of_funds = "Xử lý bằng điều tiết dòng tiền nội bộ, không đề xuất vay."
        net_benefit_vnd = 0
        primary_disb_days = None
        secondary_disb_days = None

    else:
        # D04 §VI / BF-06: Tier precedence — evaluate single-facility upper tier (>=70%) before partial (45%-<70%)
        upper_tier = [c for c in scored_eligible if c["coverage_ratio"] >= COVERAGE_FINANCE_MIN]
        partial_tier = [
            c
            for c in scored_eligible
            if COVERAGE_PARTIAL_MIN <= c["coverage_ratio"] < COVERAGE_FINANCE_MIN
        ]

        if not upper_tier and not partial_tier:
            rec_type = RecommendationTypeEnum.NOT_ELIGIBLE
            headline = "Chưa đủ độ phủ tín dụng khả dụng (< 45% nhu cầu vốn)"
            rationale = (
                "Các sản phẩm đạt điều kiện Phụ lục A chỉ phủ dưới 45% nhu cầu vốn hoặc không đạt ngưỡng khả thi; "
                "cần bổ sung TSĐB, công nợ xác nhận hoặc vốn chủ sở hữu."
            )
            primary_opt = None
            secondary_opt = None
            vpb_alt = None
            blended = BlendedFacilityPlan(
                is_blended=False,
                facilities=[],
                owner_equity_contribution_vnd=need_vnd,
                total_covered_vnd=0,
                estimated_interest_cost_vnd=0,
            )
            checklist = []
            use_of_funds = "Chưa đủ điều kiện cấu trúc khoản vay; ưu tiên bổ sung nguồn bảo đảm."
            net_benefit_vnd = 0
            primary_disb_days = None
            secondary_disb_days = None
        else:
            if upper_tier:
                p1 = upper_tier[0]
            else:
                p1 = partial_tier[0]

            p1_amt = int(p1["limit_vnd"])
            p1_cov_ratio = p1_amt / max(1, need_vnd)
            p1_cost = int(p1["cost_vnd"])
            facilities: list[dict[str, Any]] = [
                {
                    "product_id": p1["product_id"],
                    "provider": p1["provider"],
                    "amount_vnd": p1_amt,
                    "share_pct": round(p1_cov_ratio * 100.0, 2),
                    "cost_vnd": p1_cost,
                }
            ]

            # R-18 secondary evaluation ONLY for 70% <= c <= 99.9% inclusive (no stacking above 99.9% or below 70%)
            residual_vnd = need_vnd - p1_amt
            if (
                upper_tier
                and STACKING_COVERAGE_MIN <= p1_cov_ratio <= STACKING_COVERAGE_MAX
                and residual_vnd >= MIN_FACILITY_VND
            ):
                p1_pool = p1.get("pool_key")
                p1_pool_base = Decimal(int(p1.get("pool_base_vnd") or 0))
                p1_adv = Decimal(str(p1.get("advance_rate") or "1"))
                p1_pool_used = (
                    (Decimal(p1_amt) / p1_adv)
                    if (p1_pool and p1_adv > 0)
                    else Decimal(0)
                )
                existing_alias_ids = {"P-EXIST", "P-VPB-LIMIT"}

                sec_candidates: list[dict[str, Any]] = []
                for cand in scored_eligible:
                    if cand["product_id"] == p1["product_id"]:
                        continue
                    if p1["product_id"] in existing_alias_ids and cand["product_id"] in existing_alias_ids:
                        continue
                    cap_res = int(cand["max_capacity_vnd"])
                    if cand.get("pool_key") and cand.get("pool_key") == p1_pool and p1_pool_base > 0:
                        cand_adv = Decimal(str(cand.get("advance_rate") or "1"))
                        if cand_adv <= 0:
                            continue
                        rem_pool = max(Decimal(0), p1_pool_base - p1_pool_used)
                        cap_res = min(cap_res, int(rem_pool * cand_adv))
                    sec_amt = min(residual_vnd, cap_res)
                    if sec_amt >= MIN_FACILITY_VND:
                        sec_bd = compute_financing_cost_breakdown(
                            sec_amt, cand["rate"], cand["priced_days"], cand["fee_pct"]
                        )
                        sec_copy = dict(cand)
                        sec_copy["max_capacity_vnd"] = sec_amt
                        sec_copy["limit_vnd"] = sec_amt
                        sec_copy["coverage_ratio"] = sec_amt / max(1, need_vnd)
                        sec_copy["interest_vnd"] = sec_bd["interest_vnd"]
                        sec_copy["fee_vnd"] = sec_bd["fee_vnd"]
                        sec_copy["cost_vnd"] = sec_bd["total_cost_vnd"]
                        sec_copy["raw_cost_vnd"] = sec_bd["raw_cost_vnd"]
                        sec_candidates.append(sec_copy)

                if sec_candidates:
                    sec_milp = optimize_blended_plan_milp(
                        residual_vnd, sec_candidates, days_of_use=days_of_use, max_facilities=1
                    )
                    if sec_milp["facilities"]:
                        f2_raw = sec_milp["facilities"][0]
                        sec_amt_final = min(residual_vnd, int(f2_raw["amount_vnd"]))
                        if sec_amt_final >= MIN_FACILITY_VND:
                            p2_src = dict(
                                next(c for c in sec_candidates if c["product_id"] == f2_raw["product_id"])
                            )
                            sec_bd_final = compute_financing_cost_breakdown(
                                sec_amt_final,
                                p2_src["rate"],
                                p2_src["priced_days"],
                                p2_src["fee_pct"],
                            )
                            p2_src["limit_vnd"] = sec_amt_final
                            p2_src["coverage_ratio"] = sec_amt_final / max(1, need_vnd)
                            p2_src["interest_vnd"] = sec_bd_final["interest_vnd"]
                            p2_src["fee_vnd"] = sec_bd_final["fee_vnd"]
                            p2_src["cost_vnd"] = sec_bd_final["total_cost_vnd"]
                            p2_src["raw_cost_vnd"] = sec_bd_final["raw_cost_vnd"]
                            facilities.append(
                                {
                                    "product_id": p2_src["product_id"],
                                    "provider": p2_src["provider"],
                                    "amount_vnd": sec_amt_final,
                                    "share_pct": round(sec_amt_final / max(1, need_vnd) * 100.0, 2),
                                    "cost_vnd": int(sec_bd_final["total_cost_vnd"]),
                                    "_rescored_cand": p2_src,
                                }
                            )

            total_covered = sum(int(f["amount_vnd"]) for f in facilities)
            total_cost = sum(int(f["cost_vnd"]) for f in facilities)
            owner_eq = max(0, need_vnd - total_covered)
            days_of_use = int(p1["priced_days"])

            f1 = facilities[0]
            p1_cov = round(f1["amount_vnd"] / max(1, need_vnd) * 100.0, 2)
            primary_opt = _to_product_option(
                p1,
                notes=f"Kênh ưu tiên #1 (độ phủ {p1_cov:.1f}%, giải ngân {p1['disbursement_days']} ngày).",
            ).model_copy(
                update={
                    "recommended_limit_vnd": f1["amount_vnd"],
                    "coverage_pct": p1_cov,
                }
            )
            primary_disb_days = p1["disbursement_days"]

            secondary_opt = None
            secondary_disb_days = None
            if len(facilities) >= 2:
                f2 = facilities[1]
                p2 = f2.get("_rescored_cand") or next(
                    c for c in scored_eligible if c["product_id"] == f2["product_id"]
                )
                p2_cov = round(f2["amount_vnd"] / max(1, need_vnd) * 100.0, 2)
                secondary_disb_days = p2["disbursement_days"]
                secondary_opt = _to_product_option(
                    p2,
                    notes=f"Kênh ghép #2 theo R-18 (bù phần thiếu {f2['amount_vnd']:,} VND).",
                ).model_copy(
                    update={
                        "recommended_limit_vnd": f2["amount_vnd"],
                        "coverage_pct": p2_cov,
                    }
                )
                facilities[1] = {k: v for k, v in f2.items() if k != "_rescored_cand"}

            blended = BlendedFacilityPlan(
                is_blended=len(facilities) >= 2,
                facilities=facilities,
                owner_equity_contribution_vnd=owner_eq,
                total_covered_vnd=total_covered,
                estimated_interest_cost_vnd=total_cost,
            )

            if upper_tier:
                if not blended.is_blended and p1["product_id"] in ("P-EXIST", "P-VPB-LIMIT"):
                    rec_type = RecommendationTypeEnum.USE_EXISTING_LIMIT
                else:
                    rec_type = RecommendationTypeEnum.FINANCE
            else:
                rec_type = RecommendationTypeEnum.PARTIAL_PLUS_OWNER

            vpb_alt = _compute_vpbank_alternative(case, p1, scored_eligible, days_of_use)
            checklist = _build_merged_checklist(
                case,
                bundle.get("credit_file_items", []),
                p1["product_id"],
                secondary_opt.product_id if secondary_opt else None,
                is_hkd,
            )

            # R-19b Pre-Submit Gate (D04 §VI / BF tr.9): triggers when borrowing proposed & no after-trough recovery in W1-W26.
            # R-19b is a gate flag, NEVER an 8th recommendation_type outcome.
            if cf["recovery_week"] is None:
                r19b_flag = True
                r19b_note = (
                    "Cổng kiểm soát R-19b (CONDITIONAL_TERM_OUT_CHECK): "
                    "Không ghi nhận dòng tiền hồi phục trên đệm sau đáy toàn cục trong 26 tuần. "
                    "RM bắt buộc xác minh lịch trả gốc nợ cũ (A-01), khả năng đảo nợ/tất toán "
                    "và nguồn thu sau tuần 26 / vụ mùa trước khi trình duyệt."
                )

            # R-20 Conservative Net Benefit (bounded by evidenced AR/e-com or prorated operating sales)
            open_ar_total = sum(as_int(a.get("con_lai_vnd")) for a in bundle.get("ar_rows", []))
            evidenced_rev = max(
                as_int(case.get("cong_no_xac_nhan_vnd")),
                as_int(case.get("doanh_thu_san_cho_ve_vnd")),
                open_ar_total,
            )
            if evidenced_rev <= 0:
                evidenced_rev = round(
                    as_int(case.get("doanh_thu_12_thang_vnd")) * days_of_use / 365.0
                )
            cost_backed_sales = round(total_covered / max(0.05, 1.0 - gm))
            protected_rev = min(evidenced_rev, cost_backed_sales)
            net_benefit_vnd = round(gm * protected_rev) - blended.estimated_interest_cost_vnd

            # Build concise headline & rationale + compliant Use-of-Funds draft
            stack_txt = (
                f"ghép {p1['product_id']} + {secondary_opt.product_id}"
                if secondary_opt
                else p1["product_id"]
            )
            if rec_type == RecommendationTypeEnum.PARTIAL_PLUS_OWNER:
                headline = (
                    f"Tài trợ {total_covered:,} VND ({stack_txt}) + Vốn chủ {owner_eq:,} VND"
                )
            else:
                headline = f"Đề xuất tài trợ {total_covered:,} VND qua {stack_txt}"

            circ29_note = ""
            if is_hkd and need_vnd <= CIRCULAR_29_LIVING_EXEMPT_VND:
                circ29_note = (
                    " Khoản vay ≤ 400 triệu VND nhưng mục đích vốn lưu động kinh doanh vẫn bắt buộc "
                    "lập phương án sử dụng vốn theo Điều 102(1) Luật TCTD 32/2024 "
                    "(không áp dụng miễn trừ vay đời sống Thông tư 29/2026)."
                )

            rationale = (
                f"Thiếu hụt tối đa {cf['factual_deficit_26w_vnd']:,} VND tại tuần {cf['min_26w_week']}, "
                f"nhu cầu kèm đệm an toàn {need_vnd:,} VND (dự kiến dùng {days_of_use} ngày). "
                f"Chi phí tài trợ ước tính {blended.estimated_interest_cost_vnd:,} VND.{circ29_note}"
            )
            use_of_funds = (
                f"Bù đắp thiếu hụt dòng tiền lưu động ngành {case['nganh']} tại tuần "
                f"{cf['min_26w_week']} ({total_covered:,} VND qua {stack_txt}); "
                f"nguồn trả nợ: {repayment_source} (Điều 102(1) Luật Các TCTD 32/2024/QH15)."
            )

    decision = DecisionPackage(
        recommendation_type=rec_type,
        headline_vi=headline,
        rationale_vi=rationale,
        primary_product=primary_opt,
        secondary_product=secondary_opt,
        blended_plan=blended,
        vpbank_alternative=vpb_alt,
        eligible_products=eligible_options,
        rejected_products=rejected_options,
        repayment_source=repayment_source,
        merged_document_checklist=checklist,
        use_of_funds_draft=use_of_funds,
        r19b_flag=r19b_flag,
        r19b_note=r19b_note,
    )

    return {
        "decision": decision,
        "days_of_use": days_of_use,
        "repayment_date": repayment_date_str,
        "net_benefit_vnd": net_benefit_vnd,
        "non_credit_levers": non_credit_levers,
        "if_borrowed": if_borrowed_trace,
        "primary_disbursement_days": primary_disb_days,
        "secondary_disbursement_days": secondary_disb_days,
    }
