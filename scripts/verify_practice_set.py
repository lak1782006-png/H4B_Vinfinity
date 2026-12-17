"""Verify deterministic cashflow & Appendix A eligibility logic against practice_set/."""

from __future__ import annotations

import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.core.cashflow import compute_cashflow_26w
from src.core.data_loader import as_int, normalize_case_row
from src.core.policy import check_appendix_a_eligibility as core_check_eligibility

DATA_DIR = ROOT / "H4B S1_Round 2_Topic 1_dataset" / "ai-working-capital-financing"
DB_PATH = DATA_DIR / "data" / "working_capital.sqlite"
CF_CSV = DATA_DIR / "practice_set" / "practice_t1_cashflow.csv"
ELIG_CSV = DATA_DIR / "practice_set" / "practice_t1_eligibility.csv"


def compute_practice_cashflow(cur: sqlite3.Cursor, case_row: sqlite3.Row) -> dict[str, str | int]:
    sme_id = case_row["sme_id"]
    rows = [
        dict(r)
        for r in cur.execute(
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
            (sme_id,),
        ).fetchall()
    ]
    cf = compute_cashflow_26w(
        opening_balance_vnd=as_int(case_row["tien_kha_dung_vnd"]),
        weekly_rows=rows,
        opex_month_vnd=as_int(case_row["chi_phi_van_hanh_thang_vnd"]),
        sme_id=str(sme_id),
        with_cfar=False,
    )
    return {
        "so_du_thap_nhat_vnd": int(cf["min_26w_bal_vnd"]),
        "tuan_so_du_thap_nhat": int(cf["min_26w_week"]),
        "tuan_am_dau_tien": "" if cf["first_neg_week"] is None else str(cf["first_neg_week"]),
    }


def check_appendix_a_eligibility(case_row: sqlite3.Row, prod: sqlite3.Row) -> tuple[int, str]:
    normalized = normalize_case_row(dict(case_row))
    ok, reason = core_check_eligibility(normalized, dict(prod))
    return (1 if ok else 0), reason


def main() -> int:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cases = {
        r["sme_id"]: r
        for r in cur.execute("SELECT * FROM working_capital_cases").fetchall()
    }
    products = {
        r["ma_san_pham"]: r
        for r in cur.execute("SELECT * FROM financing_products").fetchall()
    }

    # 1. Verify Cashflow Practice Set
    cf_total = 0
    cf_pass = 0
    cf_mismatches = []
    with CF_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            cf_total += 1
            sid = row["case_id"]
            got = compute_practice_cashflow(cur, cases[sid])
            exp = {
                "so_du_thap_nhat_vnd": int(row["so_du_thap_nhat_vnd"]),
                "tuan_so_du_thap_nhat": int(row["tuan_so_du_thap_nhat"]),
                "tuan_am_dau_tien": row["tuan_am_dau_tien"].strip(),
            }
            if got == exp:
                cf_pass += 1
            else:
                cf_mismatches.append((sid, got, exp))

    # 2. Verify Eligibility Practice Set
    el_total = 0
    el_pass = 0
    el_mismatches = []
    with ELIG_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            el_total += 1
            sid = row["case_id"]
            pid = row["ma_san_pham"]
            exp_ok = int(row["phu_hop"])
            got_ok, got_reason = check_appendix_a_eligibility(cases[sid], products[pid])
            if got_ok == exp_ok:
                el_pass += 1
            else:
                el_mismatches.append((sid, pid, got_ok, got_reason, exp_ok, row["ly_do"]))

    print(f"Cashflow Verification   : {cf_pass}/{cf_total} passed")
    print(f"Eligibility Verification: {el_pass}/{el_total} passed")

    if cf_mismatches:
        print("\n--- Cashflow Mismatches (up to 10) ---")
        for m in cf_mismatches[:10]:
            print(m)
    if el_mismatches:
        print("\n--- Eligibility Mismatches (up to 20) ---")
        for m in el_mismatches[:20]:
            print(m)

    return 0 if (cf_pass == cf_total and el_pass == el_total) else 1


if __name__ == "__main__":
    raise SystemExit(main())
