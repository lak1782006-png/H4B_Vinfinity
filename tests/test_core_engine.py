"""Unit & regression tests for deterministic Layer A (`src/core/`)."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

import pytest

from backend.schemas import RecommendationTypeEnum
from src.core import data_loader
from src.core.cashflow import (
    compute_cashflow_26w,
    compute_monte_carlo_cfar,
    compute_working_capital_metrics,
    simulate_what_if_cashflow,
)
from src.core.data_loader import (
    load_case_bundle,
    load_products,
    normalize_case_row,
    sqlite_available,
)
from src.core.governance import collect_allowed_numbers, compute_sla_status, verify_numbers
from src.core.policy import (
    check_appendix_a_eligibility,
    evaluate_decision,
    optimize_blended_plan_milp,
)

DATA_DIR = (
    Path(__file__).resolve().parent.parent
    / "H4B S1_Round 2_Topic 1_dataset"
    / "ai-working-capital-financing"
)
CF_CSV = DATA_DIR / "practice_set" / "practice_t1_cashflow.csv"
ELIG_CSV = DATA_DIR / "practice_set" / "practice_t1_eligibility.csv"


def _analyze(sme_id: str) -> tuple[dict, dict, dict, dict]:
    bundle = load_case_bundle(sme_id)
    case = bundle["case"]
    cf = compute_cashflow_26w(
        opening_balance_vnd=int(case["tien_kha_dung_vnd"]),
        weekly_rows=bundle["weekly_rows"],
        opex_month_vnd=int(case["chi_phi_van_hanh_thang_vnd"]),
        sme_id=sme_id,
        reference_date=str(case["reference_date"]),
        critical_payment_date=str(case.get("ngay_chi_trong_yeu") or ""),
        with_cfar=True,
    )
    wc = compute_working_capital_metrics(
        case,
        bundle["ar_rows"],
        bundle["ap_rows"],
        bundle.get("bank_inflows_12m_vnd"),
    )
    dec_res = evaluate_decision(bundle, cf, wc, load_products())
    return bundle, cf, wc, dec_res


@pytest.mark.skipif(not sqlite_available(), reason="SQLite dataset not present locally")
def test_practice_set_50_cashflow_and_684_eligibility() -> None:
    conn = sqlite3.connect(data_loader.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cases = {
            r["sme_id"]: normalize_case_row(dict(r))
            for r in conn.execute("SELECT * FROM working_capital_cases").fetchall()
        }
        products = {p["ma_san_pham"]: p for p in load_products()}

        cf_total = 0
        cf_pass = 0
        with CF_CSV.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                cf_total += 1
                sid = row["case_id"]
                weekly = [
                    dict(r)
                    for r in conn.execute(
                        """
                        SELECT CAST(tuan AS INTEGER) AS tuan,
                               ngay_bat_dau,
                               ngay_ket_thuc,
                               CAST(thu_ky_vong_vnd AS INTEGER) AS thu_ky_vong_vnd,
                               CAST(chi_ky_vong_vnd AS INTEGER) AS chi_ky_vong_vnd
                        FROM weekly_cashflow_forecast
                        WHERE sme_id = ?
                        ORDER BY CAST(tuan AS INTEGER) ASC
                        """,
                        (sid,),
                    ).fetchall()
                ]
                cf = compute_cashflow_26w(
                    opening_balance_vnd=int(cases[sid]["tien_kha_dung_vnd"]),
                    weekly_rows=weekly,
                    opex_month_vnd=int(cases[sid]["chi_phi_van_hanh_thang_vnd"]),
                    sme_id=sid,
                    with_cfar=False,
                )
                first_neg = "" if cf["first_neg_week"] is None else str(cf["first_neg_week"])
                if (
                    cf["min_26w_bal_vnd"] == int(row["so_du_thap_nhat_vnd"])
                    and cf["min_26w_week"] == int(row["tuan_so_du_thap_nhat"])
                    and first_neg == row["tuan_am_dau_tien"].strip()
                ):
                    cf_pass += 1

        el_total = 0
        el_pass = 0
        with ELIG_CSV.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                el_total += 1
                ok, _ = check_appendix_a_eligibility(
                    cases[row["case_id"]], products[row["ma_san_pham"]]
                )
                if int(ok) == int(row["phu_hop"]):
                    el_pass += 1

        assert cf_total == 50 and cf_pass == 50
        assert el_total == 684 and el_pass == 684
    finally:
        conn.close()


def test_four_demo_cases_end_to_end() -> None:
    # Ca 1: SME0009 (Market scope + VPBank Alternative break-even 9.77%)
    _, cf1, _, res1 = _analyze("SME0009")
    d1 = res1["decision"]
    assert cf1["need_with_buffer_26w_vnd"] == 5_306_000_000
    assert res1["days_of_use"] == 124
    assert d1.recommendation_type == RecommendationTypeEnum.FINANCE
    assert d1.primary_product is not None and d1.primary_product.product_id == "P-MB-WC"
    assert d1.vpbank_alternative is not None
    assert d1.vpbank_alternative.product_id == "P-VPB-REV"
    assert d1.vpbank_alternative.break_even_rate_pct == 9.77

    # Ca 2: SME1091 (VPBank scope + What-If +1w stacked & +2w PARTIAL_PLUS_OWNER)
    b2, cf2, wc2, res2 = _analyze("SME1091")
    d2 = res2["decision"]
    assert cf2["need_with_buffer_26w_vnd"] == 4_035_000_000
    assert res2["days_of_use"] == 54
    assert d2.primary_product is not None and d2.primary_product.product_id == "P-VPB-FACT"

    cf2_1w = simulate_what_if_cashflow(b2, ar_delay_weeks=1)
    dec2_1w = evaluate_decision(b2, cf2_1w, wc2, load_products())["decision"]
    assert cf2_1w["need_with_buffer_26w_vnd"] == 6_018_000_000
    assert dec2_1w.blended_plan.is_blended is True
    assert len(dec2_1w.blended_plan.facilities) == 2
    assert dec2_1w.blended_plan.facilities[0]["product_id"] == "P-VPB-FACT"
    assert dec2_1w.blended_plan.total_covered_vnd > 4_415_200_000

    cf2_2w = simulate_what_if_cashflow(b2, ar_delay_weeks=2)
    dec2_2w = evaluate_decision(b2, cf2_2w, wc2, load_products())["decision"]
    assert cf2_2w["need_with_buffer_26w_vnd"] == 8_001_000_000
    assert dec2_2w.recommendation_type == RecommendationTypeEnum.PARTIAL_PLUS_OWNER

    # Ca 3: SME0007 (Structural loss R-19)
    _, cf3, _, res3 = _analyze("SME0007")
    d3 = res3["decision"]
    assert cf3["need_with_buffer_26w_vnd"] == 3_349_000_000
    assert d3.recommendation_type == RecommendationTypeEnum.DO_NOT_BORROW_STRUCTURAL
    assert d3.primary_product is None
    assert len(d3.eligible_products) == 6
    assert res3["if_borrowed"] is not None
    assert (
        res3["if_borrowed"]["w26_balance_if_borrowed_vnd"]
        < res3["if_borrowed"]["w26_balance_without_loan_vnd"]
    )

    # Ca 4: SME1338 (HKD urgent 2d + DQ06 + SLA lock)
    b4, cf4, wc4, res4 = _analyze("SME1338")
    d4 = res4["decision"]
    assert cf4["need_with_buffer_26w_vnd"] == 368_000_000
    assert res4["days_of_use"] == 23
    assert d4.primary_product is not None and d4.primary_product.product_id == "P-VPB-OD-HDDT"
    assert d4.primary_product.interest_rate_pct == 20.4
    assert wc4["dq06_passed"] is True
    assert any(
        p.product_id == "P-VPB-HKD" and not p.eligible for p in d4.rejected_products
    )
    eff_days, sla_ok = compute_sla_status(
        res4["primary_disbursement_days"],
        cf4["explicit_critical_days"],
        b4["case"]["missing_docs_count"],
    )
    assert eff_days == 3 and sla_ok is False


@pytest.mark.skipif(not sqlite_available(), reason="SQLite dataset not present locally")
def test_r19b_persistent_gap_hkds_flagged() -> None:
    _, cf, _, res = _analyze("SME1301")
    d = res["decision"]
    assert cf["recovery_week"] is None
    assert d.r19b_flag is True
    assert d.recommendation_type == RecommendationTypeEnum.CONDITIONAL_TERM_OUT_CHECK


def test_scipy_milp_optimizer_single_vs_stacked() -> None:
    cands = [
        {
            "product_id": "P-A",
            "provider": "BankA",
            "product_name": "Facility A",
            "max_capacity_vnd": 3_000_000_000,
            "limit_vnd": 3_000_000_000,
            "rate": 0.10,
            "fee_pct": 0.005,
            "cost_vnd": 50_000_000,
            "disbursement_days": 3,
            "excluded_by_tenor": False,
            "score": 90.0,
        },
        {
            "product_id": "P-B",
            "provider": "BankB",
            "product_name": "Facility B",
            "max_capacity_vnd": 1_500_000_000,
            "limit_vnd": 1_500_000_000,
            "rate": 0.14,
            "fee_pct": 0.005,
            "cost_vnd": 30_000_000,
            "disbursement_days": 2,
            "excluded_by_tenor": False,
            "score": 75.0,
        },
    ]
    single = optimize_blended_plan_milp(2_000_000_000, cands, days_of_use=60)
    assert single["is_blended"] is False
    assert single["total_covered_vnd"] == 2_000_000_000

    stacked = optimize_blended_plan_milp(4_000_000_000, cands, days_of_use=60)
    assert stacked["is_blended"] is True
    assert stacked["total_covered_vnd"] == 4_000_000_000
    assert stacked["facilities"][0]["product_id"] == "P-A"
    assert stacked["facilities"][0]["amount_vnd"] == 3_000_000_000
    assert stacked["facilities"][1]["product_id"] == "P-B"
    assert stacked["facilities"][1]["amount_vnd"] == 1_000_000_000


def test_monte_carlo_cfar_monotonic_and_deterministic() -> None:
    bundle = load_case_bundle("SME0009")
    run1 = compute_monte_carlo_cfar(
        bundle["case"]["tien_kha_dung_vnd"], bundle["weekly_rows"], sme_id="SME0009"
    )
    run2 = compute_monte_carlo_cfar(
        bundle["case"]["tien_kha_dung_vnd"], bundle["weekly_rows"], sme_id="SME0009"
    )
    assert run1 == run2
    assert len(run1) == 26
    for pt in run1:
        assert pt["cfar_p95_vnd"] <= pt["cfar_p90_vnd"] <= pt["cfar_p50_vnd"]


def test_verify_numbers_and_user_hypothetical_quarantine() -> None:
    bundle, cf, wc, res = _analyze("SME0009")
    allowed = collect_allowed_numbers(
        case_summary=bundle["case"],
        gap_metrics=cf,
        decision=res["decision"],
        wc_metrics=wc,
        trace=res,
    )
    good = (
        "Theo Điều 102(1) Luật 32/2024 và Thông tư 29/2026 (ngày 15/08/2026), "
        "SME0009 cần 5,306 tỷ VND tại tuần 4; gói VPBank P-VPB-REV hòa vốn ở 9,77%/năm."
    )
    ok_good, bad_tokens = verify_numbers(good, allowed)
    assert ok_good is True and bad_tokens == []

    # Reject hallucinated / unverified user hypothetical figure
    hallucinated = "SME0009 cần 9,999 tỷ VND và lãi suất ưu đãi 3,5%/năm."
    ok_bad, unverified = verify_numbers(hallucinated, allowed)
    assert ok_bad is False
    assert len(unverified) == 2


def test_zero_sqlite_fallback_matches_demo_cases(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(data_loader, "DB_PATH", Path("Z:/nonexistent/working_capital.sqlite"))
    assert data_loader.sqlite_available() is False
    for sid, expected_need in (
        ("SME0009", 5_306_000_000),
        ("SME1091", 4_035_000_000),
        ("SME0007", 3_349_000_000),
        ("SME1338", 368_000_000),
    ):
        _, cf, _, _ = _analyze(sid)
        assert cf["need_with_buffer_26w_vnd"] == expected_need
