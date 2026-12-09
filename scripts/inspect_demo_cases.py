"""Read-only inspection of mandatory demo cases and Case 4 (Hộ kinh doanh) candidates."""

from __future__ import annotations

import json
import math
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = (
    ROOT
    / "H4B S1_Round 2_Topic 1_dataset"
    / "ai-working-capital-financing"
    / "data"
    / "working_capital.sqlite"
)


def ceil_million(value: float) -> int:
    if value <= 0:
        return 0
    return int(math.ceil(value / 1_000_000) * 1_000_000)


def compute_cashflow_summary(cur: sqlite3.Cursor, sme_id: str, opening_balance: int, opex_month: int) -> dict:
    rows = cur.execute(
        """
        SELECT CAST(tuan AS INTEGER) AS tuan,
               CAST(thu_ky_vong_vnd AS INTEGER) AS thu,
               CAST(chi_ky_vong_vnd AS INTEGER) AS chi,
               CAST(so_du_cuoi_vnd AS INTEGER) AS db_end
        FROM weekly_cashflow_forecast
        WHERE sme_id = ?
        ORDER BY CAST(tuan AS INTEGER) ASC
        """,
        (sme_id,),
    ).fetchall()

    safety_buffer = max(round((14 / 30) * opex_month / 1000) * 1000, 30_000_000)
    b = opening_balance
    min_26_bal = None
    min_26_week = None
    min_13_bal = None
    min_13_week = None
    first_neg_week = None
    first_below_buffer_week = None
    max_mismatch = 0

    for tuan, thu, chi, db_end in rows:
        b = b + thu - chi
        max_mismatch = max(max_mismatch, abs(b - db_end))
        if first_neg_week is None and b < 0:
            first_neg_week = tuan
        if first_below_buffer_week is None and b < safety_buffer:
            first_below_buffer_week = tuan
        if min_26_bal is None or b < min_26_bal:
            min_26_bal = b
            min_26_week = tuan
        if tuan <= 13 and (min_13_bal is None or b < min_13_bal):
            min_13_bal = b
            min_13_week = tuan

    factual_deficit_26w = max(0, -(min_26_bal or 0))
    need_26w = ceil_million(max(0, safety_buffer - (min_26_bal or 0)))
    need_13w = ceil_million(max(0, safety_buffer - (min_13_bal or 0)))

    return {
        "safety_buffer_vnd": safety_buffer,
        "min_26w_bal_vnd": min_26_bal,
        "min_26w_week": min_26_week,
        "min_13w_bal_vnd": min_13_bal,
        "min_13w_week": min_13_week,
        "first_neg_week": first_neg_week,
        "first_below_buffer_week": first_below_buffer_week,
        "factual_deficit_26w_vnd": factual_deficit_26w,
        "need_with_buffer_26w_vnd": need_26w,
        "need_with_buffer_13w_vnd": need_13w,
        "db_end_max_diff": max_mismatch,
    }


def summarize_case(cur: sqlite3.Cursor, row: sqlite3.Row) -> dict:
    sme_id = row["sme_id"]
    opening_bal = int(float(row["tien_kha_dung_vnd"] or 0))
    opex_month = int(float(row["chi_phi_van_hanh_thang_vnd"] or 0))
    cf = compute_cashflow_summary(cur, sme_id, opening_bal, opex_month)
    missing_docs = cur.execute(
        "SELECT COUNT(*) FROM credit_file_items WHERE sme_id = ? AND trang_thai = 'thieu'",
        (sme_id,),
    ).fetchone()[0]
    ar_overdue = cur.execute(
        "SELECT COALESCE(SUM(CAST(con_lai_vnd AS INTEGER)), 0) FROM accounts_receivable WHERE sme_id = ? AND trang_thai = 'qua_han'",
        (sme_id,),
    ).fetchone()[0]

    return {
        "sme_id": sme_id,
        "ten_doanh_nghiep": row["ten_doanh_nghiep"],
        "loai_hinh": row["loai_hinh"],
        "ma_nganh": row["ma_nganh"],
        "nganh": row["nganh"],
        "pham_vi_tu_van": row["pham_vi_tu_van"],
        "so_nam_hoat_dong": int(float(row["so_nam_hoat_dong"] or 0)),
        "so_thang_hoat_dong": int(float(row["so_thang_hoat_dong"] or 0)),
        "doanh_thu_12_thang_vnd": int(float(row["doanh_thu_12_thang_vnd"] or 0)),
        "loi_nhuan_gop_pct": float(row["loi_nhuan_gop_pct"] or 0),
        "chi_phi_van_hanh_tren_doanh_thu": float(row["chi_phi_van_hanh_tren_doanh_thu"] or 0),
        "tien_kha_dung_vnd": opening_bal,
        "nhom_no_cic": int(float(row["nhom_no_cic"] or 0)),
        "no_qua_han": int(float(row["no_qua_han"] or 0)),
        "ngan_hang_chinh": row["ngan_hang_chinh"],
        "han_muc_chua_dung_vnd": int(float(row["han_muc_chua_dung_vnd"] or 0)),
        "loai_tsbd": row["loai_tsbd"],
        "gia_tri_tsbd_vnd": int(float(row["gia_tri_tsbd_vnd"] or 0)),
        "cong_no_xac_nhan_vnd": int(float(row["cong_no_xac_nhan_vnd"] or 0)),
        "chi_phi_don_hang_vnd": int(float(row["chi_phi_don_hang_vnd"] or 0)),
        "doanh_thu_san_cho_ve_vnd": int(float(row["doanh_thu_san_cho_ve_vnd"] or 0)),
        "co_hoa_don_dien_tu": int(float(row["co_hoa_don_dien_tu"] or 0)),
        "ngay_chi_trong_yeu": row["ngay_chi_trong_yeu"],
        "missing_docs_count": missing_docs,
        "ar_overdue_vnd": ar_overdue,
        "cashflow": cf,
    }


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"SQLite dataset not found at {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    print("=== MANDATORY DEMO SITUATIONS (1-3) ===")
    for sid in ("SME0009", "SME1091", "SME0007"):
        row = cur.execute("SELECT * FROM working_capital_cases WHERE sme_id = ?", (sid,)).fetchone()
        print(json.dumps(summarize_case(cur, row), ensure_ascii=False, indent=2))

    print("\n=== TOP 5 HO KINH DOANH CANDIDATES (CASE 4) ===")
    hkd_rows = cur.execute(
        """
        SELECT w.*, MIN(CAST(f.so_du_cuoi_vnd AS INTEGER)) AS min_bal
        FROM working_capital_cases w
        JOIN weekly_cashflow_forecast f ON w.sme_id = f.sme_id
        WHERE w.loai_hinh = 'Hộ kinh doanh'
          AND CAST(w.no_qua_han AS INTEGER) = 0
        GROUP BY w.sme_id
        HAVING min_bal < 0
        ORDER BY CAST(w.co_hoa_don_dien_tu AS INTEGER) DESC, min_bal ASC
        LIMIT 5
        """
    ).fetchall()
    for row in hkd_rows:
        print(json.dumps(summarize_case(cur, row), ensure_ascii=False, indent=2))

    print("\n=== BONUS: NON-PRIORITY HKD OR W14-26 ONLY CANDIDATES ===")
    late_rows = cur.execute(
        """
        SELECT w.sme_id, w.ma_nganh, w.nganh, w.co_hoa_don_dien_tu,
               MIN(CASE WHEN CAST(f.tuan AS INTEGER) <= 13 THEN CAST(f.so_du_cuoi_vnd AS INTEGER) END) AS min_13,
               MIN(CAST(f.so_du_cuoi_vnd AS INTEGER)) AS min_26
        FROM working_capital_cases w
        JOIN weekly_cashflow_forecast f ON w.sme_id = f.sme_id
        WHERE w.loai_hinh = 'Hộ kinh doanh'
          AND CAST(w.no_qua_han AS INTEGER) = 0
        GROUP BY w.sme_id
        HAVING min_13 >= 0 AND min_26 < 0
        LIMIT 3
        """
    ).fetchall()
    for r in late_rows:
        print(json.dumps(dict(r), ensure_ascii=False))


if __name__ == "__main__":
    main()
