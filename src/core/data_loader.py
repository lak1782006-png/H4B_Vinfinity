"""SQLite data loader with verified zero-SQLite fallback for demo cases.

All numeric columns in `working_capital.sqlite` are stored as TEXT (D-05), so
queries explicitly CAST numeric fields and Python helpers normalize types.
"""

from __future__ import annotations

import copy
import sqlite3
from pathlib import Path
from typing import Any

from src.core.fallback_fixtures import FALLBACK_DEMO_BUNDLES, FALLBACK_PRODUCTS
from src.core.params import REFERENCE_DATE_DEFAULT

ROOT = Path(__file__).resolve().parent.parent.parent
DB_PATH = (
    ROOT
    / "H4B S1_Round 2_Topic 1_dataset"
    / "ai-working-capital-financing"
    / "data"
    / "working_capital.sqlite"
)

DEMO_ORDER: tuple[str, ...] = ("SME0009", "SME1091", "SME0007", "SME1338")

_INT_CASE_FIELDS = (
    "nam_thanh_lap",
    "so_nam_hoat_dong",
    "so_thang_hoat_dong",
    "co_hoa_don_dien_tu",
    "so_nhan_su",
    "doanh_thu_12_thang_vnd",
    "chi_phi_van_hanh_thang_vnd",
    "ngan_sach_doanh_thu_thang_vnd",
    "tien_kha_dung_vnd",
    "so_du_so_sach_vnd",
    "nhom_no_cic",
    "no_qua_han",
    "du_no_hien_huu_vnd",
    "han_muc_tong_vnd",
    "han_muc_chua_dung_vnd",
    "gia_tri_tsbd_vnd",
    "cong_no_xac_nhan_vnd",
    "doanh_thu_san_cho_ve_vnd",
    "chi_phi_don_hang_vnd",
    "chung_tu_xuat_vnd",
    "co_chuong_trinh_chuoi",
    "co_bo_chung_tu_xuat",
    "so_ngay_co_the_tu_xoay",
)

_FLOAT_CASE_FIELDS = (
    "loi_nhuan_gop_pct",
    "chi_phi_van_hanh_tren_doanh_thu",
    "lai_suat_han_muc_hien_huu",
)

_INT_PRODUCT_FIELDS = (
    "so_ngay_giai_ngan",
    "ky_han_toi_da_ngay",
    "han_muc_toi_da_vnd",
    "cic_toi_da",
    "so_nam_hoat_dong_toi_thieu",
    "doanh_thu_toi_thieu_vnd",
    "yeu_cau_chuong_trinh_scf",
    "so_thang_hoat_dong_toi_thieu",
)

_FLOAT_PRODUCT_FIELDS = (
    "lai_suat_nam_toi_thieu",
    "lai_suat_nam_toi_da",
    "phi_khoan_vay_pct",
    "ty_le_ung_truoc",
)

_PRODUCTS_CACHE: dict[str, list[dict[str, Any]]] = {}
_BUNDLE_CACHE: dict[tuple[str, str], dict[str, Any]] = {}


def as_int(val: Any) -> int:
    if val is None or val == "":
        return 0
    return int(float(val))


def as_float(val: Any) -> float:
    if val is None or val == "":
        return 0.0
    return float(val)


def sqlite_available() -> bool:
    return DB_PATH.exists()


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def normalize_case_row(
    raw: dict[str, Any],
    *,
    missing_docs_count: int = 0,
    ar_overdue_vnd: int = 0,
) -> dict[str, Any]:
    case = dict(raw)
    for field in _INT_CASE_FIELDS:
        case[field] = as_int(case.get(field))
    for field in _FLOAT_CASE_FIELDS:
        case[field] = as_float(case.get(field))
    case["missing_docs_count"] = int(missing_docs_count)
    case["ar_overdue_vnd"] = int(ar_overdue_vnd)
    case["reference_date"] = str(case.get("ngay_danh_gia") or REFERENCE_DATE_DEFAULT)
    return case


def normalize_product_row(raw: dict[str, Any]) -> dict[str, Any]:
    prod = dict(raw)
    for field in _INT_PRODUCT_FIELDS:
        prod[field] = as_int(prod.get(field))
    for field in _FLOAT_PRODUCT_FIELDS:
        prod[field] = as_float(prod.get(field))
    return prod


def load_products() -> list[dict[str, Any]]:
    cache_key = str(DB_PATH) if DB_PATH.exists() else "__fallback__"
    if cache_key in _PRODUCTS_CACHE:
        return copy.deepcopy(_PRODUCTS_CACHE[cache_key])

    if DB_PATH.exists():
        conn = _connect()
        try:
            rows = conn.execute("SELECT * FROM financing_products").fetchall()
            normalized = [normalize_product_row(dict(r)) for r in rows]
        finally:
            conn.close()
    else:
        normalized = [normalize_product_row(p) for p in FALLBACK_PRODUCTS]

    _PRODUCTS_CACHE[cache_key] = normalized
    return copy.deepcopy(normalized)


def case_exists(sme_id: str) -> bool:
    if DB_PATH.exists():
        conn = _connect()
        try:
            row = conn.execute(
                "SELECT 1 FROM working_capital_cases WHERE sme_id = ? LIMIT 1",
                (sme_id,),
            ).fetchone()
            return row is not None
        finally:
            conn.close()
    return sme_id in FALLBACK_DEMO_BUNDLES


def list_case_ids(only_demo: bool = True, limit: int = 50) -> list[str]:
    if only_demo or not DB_PATH.exists():
        return list(DEMO_ORDER)

    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT sme_id FROM working_capital_cases ORDER BY sme_id ASC LIMIT ?",
            (limit,),
        ).fetchall()
        ids = [str(r["sme_id"]) for r in rows]
    finally:
        conn.close()

    # Keep mandatory demo cases visible first when listing mixed cases
    ordered = list(DEMO_ORDER)
    for sid in ids:
        if sid not in DEMO_ORDER and len(ordered) < limit:
            ordered.append(sid)
    return ordered


def load_case_bundle(sme_id: str) -> dict[str, Any]:
    """Load normalized case profile, 26w cashflow, checklist, AR/AP, and 12m inflows."""
    use_sqlite = DB_PATH.exists()
    cache_key = (str(DB_PATH) if use_sqlite else "__fallback__", sme_id)
    if cache_key in _BUNDLE_CACHE:
        return copy.deepcopy(_BUNDLE_CACHE[cache_key])

    if use_sqlite:
        conn = _connect()
        try:
            row = conn.execute(
                "SELECT * FROM working_capital_cases WHERE sme_id = ?",
                (sme_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Unknown sme_id: {sme_id}")

            missing_docs = conn.execute(
                "SELECT COUNT(*) FROM credit_file_items WHERE sme_id = ? AND trang_thai = 'thieu'",
                (sme_id,),
            ).fetchone()[0]
            ar_overdue = conn.execute(
                "SELECT COALESCE(SUM(CAST(con_lai_vnd AS INTEGER)), 0) "
                "FROM accounts_receivable WHERE sme_id = ? AND trang_thai = 'qua_han'",
                (sme_id,),
            ).fetchone()[0]
            inflows_12m = conn.execute(
                "SELECT COALESCE(SUM(CAST(so_tien_vnd AS INTEGER)), 0) "
                "FROM bank_transactions WHERE sme_id = ? "
                "AND huong = 'ghi_co' AND loai = 'thu_khach_hang'",
                (sme_id,),
            ).fetchone()[0]
            weekly = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT CAST(tuan AS INTEGER) AS tuan,
                           ngay_bat_dau,
                           ngay_ket_thuc,
                           CAST(thu_ky_vong_vnd AS INTEGER) AS thu_ky_vong_vnd,
                           CAST(chi_ky_vong_vnd AS INTEGER) AS chi_ky_vong_vnd,
                           CAST(so_du_cuoi_vnd AS INTEGER) AS so_du_cuoi_vnd
                    FROM weekly_cashflow_forecast
                    WHERE sme_id = ?
                    ORDER BY CAST(tuan AS INTEGER) ASC
                    """,
                    (sme_id,),
                ).fetchall()
            ]
            items = [
                dict(r)
                for r in conn.execute(
                    "SELECT ma_ho_so, ten_ho_so, trang_thai "
                    "FROM credit_file_items WHERE sme_id = ?",
                    (sme_id,),
                ).fetchall()
            ]
            ar_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT invoice_id,
                           ngay_thu_du_kien,
                           CAST(con_lai_vnd AS INTEGER) AS con_lai_vnd,
                           CAST(xac_nhan_cong_no AS INTEGER) AS xac_nhan_cong_no,
                           trang_thai
                    FROM accounts_receivable
                    WHERE sme_id = ? AND trang_thai != 'da_thu'
                    ORDER BY CAST(con_lai_vnd AS INTEGER) DESC
                    """,
                    (sme_id,),
                ).fetchall()
            ]
            ap_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT bill_id,
                           han_thanh_toan,
                           CAST(con_lai_vnd AS INTEGER) AS con_lai_vnd,
                           trang_thai
                    FROM accounts_payable
                    WHERE sme_id = ? AND trang_thai != 'da_tra'
                    ORDER BY CAST(con_lai_vnd AS INTEGER) DESC
                    """,
                    (sme_id,),
                ).fetchall()
            ]
            case = normalize_case_row(
                dict(row),
                missing_docs_count=as_int(missing_docs),
                ar_overdue_vnd=as_int(ar_overdue),
            )
            bundle = {
                "case": case,
                "weekly_rows": weekly,
                "credit_file_items": items,
                "ar_rows": ar_rows,
                "ap_rows": ap_rows,
                "bank_inflows_12m_vnd": as_int(inflows_12m),
                "is_sqlite": True,
            }
        finally:
            conn.close()
    else:
        if sme_id not in FALLBACK_DEMO_BUNDLES:
            raise KeyError(f"Unknown sme_id (fallback mode): {sme_id}")
        raw_bundle = FALLBACK_DEMO_BUNDLES[sme_id]
        case = normalize_case_row(
            raw_bundle["case"],
            missing_docs_count=as_int(raw_bundle["missing_docs_count"]),
            ar_overdue_vnd=as_int(raw_bundle["ar_overdue_vnd"]),
        )
        bundle = {
            "case": case,
            "weekly_rows": copy.deepcopy(raw_bundle["weekly_rows"]),
            "credit_file_items": copy.deepcopy(raw_bundle["credit_file_items"]),
            "ar_rows": copy.deepcopy(raw_bundle["ar_rows"]),
            "ap_rows": copy.deepcopy(raw_bundle["ap_rows"]),
            "bank_inflows_12m_vnd": as_int(raw_bundle["bank_inflows_12m_vnd"]),
            "is_sqlite": False,
        }

    _BUNDLE_CACHE[cache_key] = bundle
    return copy.deepcopy(bundle)
