"""Verify deterministic cashflow & Appendix A eligibility logic against practice_set/."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "H4B S1_Round 2_Topic 1_dataset" / "ai-working-capital-financing"
DB_PATH = DATA_DIR / "data" / "working_capital.sqlite"
CF_CSV = DATA_DIR / "practice_set" / "practice_t1_cashflow.csv"
ELIG_CSV = DATA_DIR / "practice_set" / "practice_t1_eligibility.csv"


def _int(val: object) -> int:
    if val is None or val == "":
        return 0
    return int(float(val))


def compute_practice_cashflow(cur: sqlite3.Cursor, case_row: sqlite3.Row) -> dict[str, str | int]:
    sme_id = case_row["sme_id"]
    b = _int(case_row["tien_kha_dung_vnd"])
    rows = cur.execute(
        """
        SELECT CAST(tuan AS INTEGER) AS tuan,
               CAST(thu_ky_vong_vnd AS INTEGER) AS thu,
               CAST(chi_ky_vong_vnd AS INTEGER) AS chi
        FROM weekly_cashflow_forecast
        WHERE sme_id = ?
        ORDER BY CAST(tuan AS INTEGER) ASC
        """,
        (sme_id,),
    ).fetchall()

    min_bal = None
    min_week = None
    first_neg_week = ""
    for tuan, thu, chi in rows:
        b = b + thu - chi
        if first_neg_week == "" and b < 0:
            first_neg_week = str(tuan)
        if min_bal is None or b < min_bal:
            min_bal = b
            min_week = tuan

    return {
        "so_du_thap_nhat_vnd": int(min_bal or 0),
        "tuan_so_du_thap_nhat": int(min_week or 0),
        "tuan_am_dau_tien": first_neg_week,
    }


def check_appendix_a_eligibility(case_row: sqlite3.Row, prod: sqlite3.Row) -> tuple[int, str]:
    scope = case_row["pham_vi_tu_van"]
    loai_hinh = case_row["loai_hinh"]
    prod_id = prod["ma_san_pham"]
    prod_scope = prod["pham_vi"]
    prod_bank = prod["nha_cung_cap"]
    prod_target = prod["doi_tuong"]

    # Condition 1: Advisory scope & segmentation
    if scope == "thi_truong" and prod_scope == "tu_van_vpbank":
        return 0, "Sản phẩm nằm ngoài phạm vi tư vấn thị trường"
    if scope == "chi_vpbank" and prod_bank != "VPBank":
        return 0, "Hồ sơ chỉ tư vấn sản phẩm VPBank"
    is_hkd = loai_hinh == "Hộ kinh doanh"
    if is_hkd and prod_target == "doanh_nghiep":
        return 0, "Sản phẩm chỉ dành cho doanh nghiệp"
    if not is_hkd and prod_target == "ho_kinh_doanh":
        return 0, "Sản phẩm chỉ dành cho hộ kinh doanh"

    # Condition 2: CIC & Overdue debt
    cic = _int(case_row["nhom_no_cic"])
    overdue = _int(case_row["no_qua_han"])
    cic_max = _int(prod["cic_toi_da"])
    if overdue == 1 or cic > cic_max:
        return 0, "Không đạt điều kiện CIC hoặc đang có nợ quá hạn"

    # Condition 3: Operating time
    months = _int(case_row["so_thang_hoat_dong"])
    years = _int(case_row["so_nam_hoat_dong"])
    min_months = _int(prod["so_thang_hoat_dong_toi_thieu"])
    min_years = _int(prod["so_nam_hoat_dong_toi_thieu"])
    if months < min_months or years < min_years:
        return 0, "Chưa đủ thời gian hoạt động tối thiểu"

    # Condition 4: 12-month revenue
    rev = _int(case_row["doanh_thu_12_thang_vnd"])
    min_rev = _int(prod["doanh_thu_toi_thieu_vnd"])
    if rev < min_rev:
        return 0, "Doanh thu dưới mức tối thiểu của sản phẩm"

    # Condition 5: Industry
    allowed_industries = prod["nganh_ap_dung"]
    if allowed_industries != "all":
        codes = allowed_industries.split("|")
        if case_row["ma_nganh"] not in codes:
            return 0, "Sản phẩm không áp dụng cho ngành này"

    # Condition 6: Product-specific flags (e-invoice / VPBank main bank)
    if prod_id == "P-VPB-OD-HDDT" and _int(case_row["co_hoa_don_dien_tu"]) == 0:
        return 0, "Chưa có hóa đơn điện tử cho thấu chi"
    if prod_id == "P-VPB-LIMIT" and case_row["ngan_hang_chinh"] != "VPBank":
        return 0, "Hạn mức hiện hữu không thuộc VPBank"

    # Condition 7: Supply chain program
    if _int(prod["yeu_cau_chuong_trinh_scf"]) == 1 and _int(case_row["co_chuong_trinh_chuoi"]) == 0:
        return 0, "Người mua chưa mở chương trình tài trợ chuỗi"

    # Condition 8: Collateral type requirements
    loai_tsbd = case_row["loai_tsbd"]
    gia_tri_tsbd = _int(case_row["gia_tri_tsbd_vnd"])
    req_tsbd = prod["yeu_cau_tsbd"]
    hard_types = {"bat_dong_san", "may_moc", "so_tiet_kiem"}
    inv_or_hard_types = hard_types | {"hang_ton"}

    if req_tsbd == "cung" and (loai_tsbd not in hard_types or gia_tri_tsbd <= 0):
        return 0, "Thiếu tài sản bảo đảm cứng"
    if req_tsbd == "hang_ton" and (loai_tsbd not in inv_or_hard_types or gia_tri_tsbd <= 0):
        return 0, "Không có hàng tồn hoặc tài sản mà sản phẩm nhận"
    if req_tsbd == "dat_nong_nghiep" and (loai_tsbd not in {"dat_nong_nghiep", "kho_nong_san"} or gia_tri_tsbd <= 0):
        return 0, "Thiếu tài sản nông nghiệp phù hợp"

    # Condition 10: P-VPB-REV special rule (check before or alongside funding source)
    if prod_id == "P-VPB-REV":
        has_asset_for_rev = (loai_tsbd in inv_or_hard_types) and gia_tri_tsbd > 0
        has_unsecured_rev = (cic == 1 and rev >= 20_000_000_000)
        if not (has_asset_for_rev or has_unsecured_rev):
            return 0, "Chưa đủ điều kiện tín chấp hoặc chưa có tài sản cho vay tuần hoàn"

    # Condition 9: Matching funding source
    nguon = prod["nguon_tai_san"]
    ecom_pending = _int(case_row["doanh_thu_san_cho_ve_vnd"])
    if nguon == "han_muc_hien_huu":
        if _int(case_row["han_muc_chua_dung_vnd"]) <= 0:
            return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    elif nguon == "khoan_phai_thu":
        if _int(case_row["cong_no_xac_nhan_vnd"]) <= 0:
            return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    elif nguon == "don_hang":
        if _int(case_row["chi_phi_don_hang_vnd"]) <= 0:
            return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    elif nguon == "chuoi_cung_ung":
        if _int(case_row["cong_no_xac_nhan_vnd"]) <= 0 and _int(case_row["chi_phi_don_hang_vnd"]) <= 0:
            return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    elif nguon == "chung_tu_xuat":
        if _int(case_row["co_bo_chung_tu_xuat"]) == 0 or _int(case_row["chung_tu_xac_nhan_vnd"] if "chung_tu_xac_nhan_vnd" in case_row.keys() else case_row["chung_tu_xuat_vnd"]) <= 0:
            return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    elif nguon == "san_tmdt":
        if ecom_pending <= 0:
            return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    elif nguon == "tin_chap":
        if ecom_pending > 0:
            return 0, "Đang có doanh thu sàn chờ về nên không xét kênh tín chấp chung"
    elif nguon in ("tsbd_cung", "hang_ton_hoac_tsbd", "nong_san"):
        if gia_tri_tsbd <= 0:
            return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"

    return 1, "Đạt điều kiện hồ sơ"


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
