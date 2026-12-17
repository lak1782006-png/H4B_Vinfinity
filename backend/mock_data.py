"""Verified demo case profiles, SQLite loader, and Layer A+B+C contract mocks.

Supports running without `working_capital.sqlite` (e.g. when Frontend teammates
clone the GitHub Private repository where the raw dataset is gitignored per D-05).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

from backend.schemas import (
    AltCreditRiskSignal,
    AnomalySignal,
    BlendedFacilityPlan,
    ChecklistItem,
    DecisionPackage,
    GapMetrics,
    LegalCitation,
    MLSignals,
    ProductOption,
    RecommendationTypeEnum,
    SeasonalOverlaySignal,
    ShapFactor,
    WeeklyCashflowPoint,
)

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = (
    ROOT
    / "H4B S1_Round 2_Topic 1_dataset"
    / "ai-working-capital-financing"
    / "data"
    / "working_capital.sqlite"
)

DEMO_ORDER = ("SME0009", "SME1091", "SME0007", "SME1338")


def sqlite_available() -> bool:
    return DB_PATH.exists()


LEGAL_CORPUS_SAMPLE: list[LegalCitation] = [
    LegalCitation(
        doc_id="LAW-32-2024",
        title="Luật Các tổ chức tín dụng số 32/2024/QH15",
        article="Điều 13, Điều 101, Điều 102(1)-(3)",
        effective_date="2024-07-01",
        excerpt=(
            "TCTD phải bảo mật thông tin khách hàng; phân tách thẩm định và quyết định cấp tín dụng; "
            "người vay phải chứng minh mục đích sử dụng vốn hợp pháp và khả năng trả nợ."
        ),
    ),
    LegalCitation(
        doc_id="CIR-29-2026",
        title="Thông tư 39/2016/TT-NHNN sửa đổi bởi Thông tư 29/2026/TT-NHNN",
        article="Điều 7, Điều 9 (ngưỡng 400 triệu VND)",
        effective_date="2026-08-15",
        excerpt=(
            "Khoản vay phục vụ đời sống ≤ 400 triệu VND được miễn phương án sử dụng vốn khả thi, "
            "nhưng vay vốn lưu động kinh doanh vẫn cần thông tin mục đích vốn & nguồn trả nợ."
        ),
    ),
    LegalCitation(
        doc_id="CIR-31-2024",
        title="Thông tư 31/2024/TT-NHNN",
        article="Điều 8, Điều 10 (Phân loại nợ & lây lan CIC)",
        effective_date="2024-07-01",
        excerpt=(
            "Áp dụng nguyên tắc phân loại nhóm nợ cao nhất theo CIC trên toàn hệ thống TCTD "
            "trước khi xét duyệt cấp tín dụng mới."
        ),
    ),
    LegalCitation(
        doc_id="LAW-91-2025",
        title="Luật Bảo vệ Dữ liệu Cá nhân số 91/2025/QH15 & NĐ 356/2025/NĐ-CP",
        article="Điều 9, Điều 11, Điều 25 (Consent tách rời & TIA Cục A05)",
        effective_date="2026-01-01",
        excerpt=(
            "Sự đồng ý phải tách rời theo mục đích và cho phép rút lại tức thời; "
            "chuyển DLCN qua LLM endpoint ngoài VN cần zero-retention & hồ sơ DPIA/TIA nộp Cục A05."
        ),
    ),
]


DEMO_CASE_SPECS: dict[str, dict[str, Any]] = {
    "SME0009": {
        "demo_label": "Ca 1 — So sánh Thị trường & VPBank Alternative (Phân phối FMCG)",
        "summary": {
            "sme_id": "SME0009",
            "ten_doanh_nghiep": "Công ty TNHH Việt An Đồng Bằng",
            "loai_hinh": "TNHH",
            "ma_nganh": "phan_phoi_fmcg",
            "nganh": "Phân phối hàng tiêu dùng",
            "pham_vi_tu_van": "thi_truong",
            "so_nam_hoat_dong": 15,
            "so_thang_hoat_dong": 180,
            "doanh_thu_12_thang_vnd": 60_100_713_000,
            "loi_nhuan_gop_pct": 0.2282,
            "chi_phi_van_hanh_tren_doanh_thu": 0.148,
            "tien_kha_dung_vnd": 679_344_000,
            "nhom_no_cic": 1,
            "no_qua_han": 0,
            "ngan_hang_chinh": "Vietcombank",
            "han_muc_chua_dung_vnd": 208_629_000,
            "loai_tsbd": "hang_ton",
            "gia_tri_tsbd_vnd": 15_160_000_000,
            "co_hoa_don_dien_tu": 1,
            "ngay_chi_trong_yeu": "2026-12-25",
            "missing_docs_count": 2,
            "ar_overdue_vnd": 0,
            "reference_date": "2026-12-03",
        },
        "gap": GapMetrics(
            safety_buffer_vnd=345_848_000,
            min_26w_bal_vnd=-4_959_512_000,
            min_26w_week=4,
            first_neg_week=4,
            first_below_buffer_week=4,
            factual_deficit_26w_vnd=4_959_512_000,
            need_with_buffer_26w_vnd=5_306_000_000,
            recovery_week=9,
            persistent_gap_flag=False,
        ),
        "disbursement_days": 5,
        "days_until_need_date": 22,
        "ml_signals": MLSignals(
            model_status="contract_mock",
            seasonal_overlay=SeasonalOverlaySignal(
                hidden_gap_detected=True,
                hidden_gap_weeks=[5, 6, 7],
                peak_to_trough_drop_pct=-14.8,
                summary_vi=(
                    "Lớp phủ mùa vụ ML phát hiện áp lực nhập hàng sau đỉnh T12 kéo dài sang tuần 5–7."
                ),
            ),
            alt_credit_risk=AltCreditRiskSignal(
                risk_score=0.18,
                risk_tier="LOW",
                priority_rank_pct=86.0,
                uses_cic_or_bctc=False,
                top_shap_factors=[
                    ShapFactor(
                        feature="gross_margin_buffer",
                        label_vi="Biên lợi nhuận gộp 22,82% vượt xa chi phí vận hành 14,8%",
                        impact=-0.14,
                        direction="reduces_risk",
                    ),
                    ShapFactor(
                        feature="cash_runway_months",
                        label_vi="Dòng tiền thu FMCG quay vòng nhanh (hồi phục tuần 9)",
                        impact=-0.09,
                        direction="reduces_risk",
                    ),
                ],
            ),
            anomaly_detector=AnomalySignal(
                is_anomaly=False,
                anomaly_score=0.08,
                flags=[],
                summary_vi="Không phát hiện bất thường dòng tiền hay rút vốn chủ.",
            ),
        ),
        "decision": DecisionPackage(
            recommendation_type=RecommendationTypeEnum.FINANCE,
            headline_vi="Đề xuất tài trợ 5,306 tỷ VND (kèm thẻ VPBank Alternative đứng #2)",
            rationale_vi=(
                "Doanh nghiệp có biên gộp 22,82% > chi phí vận hành 14,80%, cần 5,306 tỷ VND bù đắp "
                "đỉnh thiếu hụt tuần 4 (thâm hụt thực tế 4,960 tỷ + đệm an toàn 345,8 triệu)."
            ),
            primary_product=ProductOption(
                product_id="P-MKT-VCB-SEC",
                provider="Vietcombank",
                product_name="Hạn mức Vốn lưu động Thế chấp Hàng tồn kho",
                eligible=True,
                recommended_limit_vnd=5_306_000_000,
                interest_rate_pct=8.9,
                disbursement_days=5,
                coverage_pct=100.0,
                notes="Đứng #1 thị trường do đang là ngân hàng chính và lãi suất thấp hơn.",
            ),
            vpbank_alternative=ProductOption(
                product_id="P-VPB-SEC",
                provider="VPBank",
                product_name="VPBank Business Secured Working Capital",
                eligible=True,
                recommended_limit_vnd=5_306_000_000,
                interest_rate_pct=10.2,
                break_even_rate_pct=9.77,
                disbursement_days=3,
                coverage_pct=100.0,
                notes=(
                    "Giải ngân nhanh hơn 2 ngày; mức lãi suất hòa vốn cạnh tranh (nội bộ RM): ≤ 9,77%/năm."
                ),
            ),
            blended_plan=BlendedFacilityPlan(
                is_blended=False,
                facilities=[
                    {"product_id": "P-MKT-VCB-SEC", "amount_vnd": 5_306_000_000, "share_pct": 100.0}
                ],
                total_covered_vnd=5_306_000_000,
                estimated_interest_cost_vnd=118_058_500,
            ),
            eligible_products=[],
            rejected_products=[],
            repayment_source="Doanh thu phân phối FMCG quay vòng tuần 5–9 (hồi phục hoàn toàn ở tuần 9).",
            merged_document_checklist=[
                ChecklistItem(
                    item_code="DOC-BCTC",
                    title_vi="Báo cáo tài chính / Sổ chi tiết hàng tồn kho xác nhận TSĐB 15,16 tỷ",
                    source_product_id="P-MKT-VCB-SEC",
                    status="available",
                ),
                ChecklistItem(
                    item_code="DOC-CIC-C2",
                    title_vi="Giấy ủy quyền tra cứu CIC hợp pháp (Gate C2)",
                    source_product_id="P-MKT-VCB-SEC",
                    status="missing",
                ),
                ChecklistItem(
                    item_code="DOC-PO",
                    title_vi="Hợp đồng đầu vào / Hóa đơn điện tử lô hàng tuần 4",
                    source_product_id="P-MKT-VCB-SEC",
                    status="missing",
                ),
            ],
            use_of_funds_draft=(
                "Thanh toán tiền hàng nhập kho phân phối FMCG kỳ cao điểm tuần 4 (5,306 tỷ VND) "
                "theo Điều 102(1) Luật Các TCTD 32/2024/QH15."
            ),
        ),
    },
    "SME1091": {
        "demo_label": "Ca 2 — Chỉ VPBank & Mô phỏng What-If +2w (Cơ khí chế tạo)",
        "summary": {
            "sme_id": "SME1091",
            "ten_doanh_nghiep": "Công ty TNHH MTV Thịnh Nguyên Đồng Bằng",
            "loai_hinh": "TNHH MTV",
            "ma_nganh": "co_khi",
            "nganh": "Cơ khí chế tạo",
            "pham_vi_tu_van": "chi_vpbank",
            "so_nam_hoat_dong": 8,
            "so_thang_hoat_dong": 96,
            "doanh_thu_12_thang_vnd": 99_714_698_000,
            "loi_nhuan_gop_pct": 0.2673,
            "chi_phi_van_hanh_tren_doanh_thu": 0.2262,
            "tien_kha_dung_vnd": 1_722_765_000,
            "nhom_no_cic": 2,
            "no_qua_han": 0,
            "ngan_hang_chinh": "VPBank",
            "han_muc_chua_dung_vnd": 134_259_000,
            "loai_tsbd": "khong",
            "gia_tri_tsbd_vnd": 0,
            "cong_no_xac_nhan_vnd": 5_519_000_000,
            "co_hoa_don_dien_tu": 1,
            "ngay_chi_trong_yeu": "2026-12-19",
            "missing_docs_count": 2,
            "ar_overdue_vnd": 5_128_659_000,
            "reference_date": "2026-12-03",
        },
        "gap": GapMetrics(
            safety_buffer_vnd=877_044_000,
            min_26w_bal_vnd=-3_157_704_000,
            min_26w_week=4,
            first_neg_week=3,
            first_below_buffer_week=3,
            factual_deficit_26w_vnd=3_157_704_000,
            need_with_buffer_26w_vnd=4_035_000_000,
            recovery_week=11,
            persistent_gap_flag=False,
        ),
        "disbursement_days": 4,
        "days_until_need_date": 16,
        "ml_signals": MLSignals(
            model_status="contract_mock",
            seasonal_overlay=SeasonalOverlaySignal(
                hidden_gap_detected=True,
                hidden_gap_weeks=[3, 4, 5],
                peak_to_trough_drop_pct=-12.4,
                summary_vi="Cảnh báo rủi ro kéo dài thời gian thu công nợ từ chuỗi đối tác cơ khí.",
            ),
            alt_credit_risk=AltCreditRiskSignal(
                risk_score=0.46,
                risk_tier="MEDIUM",
                priority_rank_pct=58.0,
                uses_cic_or_bctc=False,
                top_shap_factors=[
                    ShapFactor(
                        feature="ar_overdue_ratio",
                        label_vi="Công nợ quá hạn 5,129 tỷ gây căng thẳng thanh khoản ngắn hạn",
                        impact=0.22,
                        direction="increases_risk",
                    ),
                    ShapFactor(
                        feature="confirmed_receivables",
                        label_vi="Công nợ xác nhận 5,519 tỷ đủ làm tài sản bao thanh toán",
                        impact=-0.16,
                        direction="reduces_risk",
                    ),
                ],
            ),
            anomaly_detector=AnomalySignal(
                is_anomaly=False,
                anomaly_score=0.29,
                flags=["AR_CONCENTRATION_HIGH"],
                summary_vi="Công nợ phải thu tập trung cao nhưng khớp chu kỳ sản xuất cơ khí.",
            ),
        ),
        "decision": DecisionPackage(
            recommendation_type=RecommendationTypeEnum.FINANCE,
            headline_vi="Tài trợ 4,035 tỷ VND qua Bao thanh toán Khoản phải thu VPBank",
            rationale_vi=(
                "Khách hàng nhóm nợ CIC 2 không có TSĐB cứng nhưng có 5,519 tỷ công nợ xác nhận, "
                "phù hợp sản phẩm Bao thanh toán nội bộ VPBank (P-VPB-FACT)."
            ),
            primary_product=ProductOption(
                product_id="P-VPB-FACT",
                provider="VPBank",
                product_name="VPBank Bao thanh toán Khoản phải thu xác nhận",
                eligible=True,
                recommended_limit_vnd=4_035_000_000,
                interest_rate_pct=11.4,
                disbursement_days=4,
                coverage_pct=100.0,
                notes="Chiết khấu tối đa 80% trên 5,519 tỷ công nợ xác nhận (tối đa 4,415 tỷ).",
            ),
            vpbank_alternative=None,
            blended_plan=BlendedFacilityPlan(
                is_blended=False,
                facilities=[
                    {"product_id": "P-VPB-FACT", "amount_vnd": 4_035_000_000, "share_pct": 100.0}
                ],
                total_covered_vnd=4_035_000_000,
                estimated_interest_cost_vnd=114_997_500,
            ),
            eligible_products=[],
            rejected_products=[
                ProductOption(
                    product_id="P-VPB-UNSEC",
                    provider="VPBank",
                    product_name="Tín chấp Doanh nghiệp",
                    eligible=False,
                    recommended_limit_vnd=0,
                    interest_rate_pct=13.5,
                    disbursement_days=3,
                    coverage_pct=0.0,
                    rejection_reasons=["Không đạt điều kiện CIC nhóm 1 cho khoản vay tín chấp thuần."],
                )
            ],
            repayment_source="Thu hồi 5,519 tỷ công nợ phải thu đã xác nhận trong 60–90 ngày.",
            merged_document_checklist=[
                ChecklistItem(
                    item_code="DOC-AR-CONF",
                    title_vi="Biên bản đối chiếu & xác nhận công nợ 5,519 tỷ VND",
                    source_product_id="P-VPB-FACT",
                    status="available",
                ),
                ChecklistItem(
                    item_code="DOC-CIC-C2",
                    title_vi="Giấy ủy quyền tra cứu CIC (Gate C2)",
                    source_product_id="P-VPB-FACT",
                    status="missing",
                ),
            ],
            use_of_funds_draft=(
                "Bù đắp thiếu hụt dòng tiền sản xuất cơ khí tuần 3–4 (4,035 tỷ VND) trong thời gian "
                "chờ thu hồi công nợ xác nhận; đối soát What-If nếu khách trả chậm thêm 2 tuần."
            ),
        ),
    },
    "SME0007": {
        "demo_label": "Ca 3 — Chặn lỗ Cấu trúc: Không nên vay (Logistics & Vận tải)",
        "summary": {
            "sme_id": "SME0007",
            "ten_doanh_nghiep": "Công ty TNHH MTV Hoàng Long Biên Hòa",
            "loai_hinh": "TNHH MTV",
            "ma_nganh": "logistics",
            "nganh": "Logistics và vận tải",
            "pham_vi_tu_van": "thi_truong",
            "so_nam_hoat_dong": 14,
            "so_thang_hoat_dong": 168,
            "doanh_thu_12_thang_vnd": 27_816_896_000,
            "loi_nhuan_gop_pct": 0.1524,
            "chi_phi_van_hanh_tren_doanh_thu": 0.2514,
            "tien_kha_dung_vnd": 231_134_000,
            "nhom_no_cic": 1,
            "no_qua_han": 0,
            "ngan_hang_chinh": "Agribank",
            "han_muc_chua_dung_vnd": 115_697_000,
            "loai_tsbd": "bat_dong_san",
            "gia_tri_tsbd_vnd": 6_698_000_000,
            "co_hoa_don_dien_tu": 1,
            "ngay_chi_trong_yeu": "",
            "missing_docs_count": 0,
            "ar_overdue_vnd": 192_864_000,
            "reference_date": "2026-12-03",
        },
        "gap": GapMetrics(
            safety_buffer_vnd=271_922_000,
            min_26w_bal_vnd=-3_076_525_000,
            min_26w_week=26,
            first_neg_week=4,
            first_below_buffer_week=2,
            factual_deficit_26w_vnd=3_076_525_000,
            need_with_buffer_26w_vnd=3_349_000_000,
            recovery_week=None,
            persistent_gap_flag=True,
        ),
        "disbursement_days": 5,
        "days_until_need_date": None,
        "ml_signals": MLSignals(
            model_status="contract_mock",
            seasonal_overlay=SeasonalOverlaySignal(
                hidden_gap_detected=True,
                hidden_gap_weeks=list(range(4, 27)),
                peak_to_trough_drop_pct=-18.2,
                summary_vi="Số dư âm tăng dần đều tới tuần 26 (-3,077 tỷ), không có điểm hồi phục.",
            ),
            alt_credit_risk=AltCreditRiskSignal(
                risk_score=0.84,
                risk_tier="HIGH",
                priority_rank_pct=9.0,
                uses_cic_or_bctc=False,
                top_shap_factors=[
                    ShapFactor(
                        feature="operating_margin_gap",
                        label_vi="Biên gộp 15,24% < Chi phí vận hành 25,14% (âm 9,90 điểm %)",
                        impact=0.41,
                        direction="increases_risk",
                    ),
                    ShapFactor(
                        feature="persistent_negative_slope",
                        label_vi="Dòng tiền âm lũy tiến suốt 23 tuần không tự trả được nợ",
                        impact=0.27,
                        direction="increases_risk",
                    ),
                ],
            ),
            anomaly_detector=AnomalySignal(
                is_anomaly=True,
                anomaly_score=0.79,
                flags=["STRUCTURAL_OPERATING_LOSS", "PERSISTENT_DEFICIT_W26"],
                summary_vi="Bất thường lỗ cấu trúc R-19: vay thêm sẽ làm tăng gánh nặng lãi vay.",
            ),
        ),
        "decision": DecisionPackage(
            recommendation_type=RecommendationTypeEnum.DO_NOT_BORROW_STRUCTURAL,
            headline_vi="Khuyến nghị KHÔNG VAY — Lỗ cấu trúc vận hành (R-19)",
            rationale_vi=(
                "Dù có TSĐB bất động sản 6,698 tỷ và CIC nhóm 1, biên gộp 15,24% thấp hơn chi phí "
                "vận hành 25,14% khiến dòng tiền âm liên tục tới tuần 26 (-3,077 tỷ). "
                "Vay vốn lưu động lúc này không tạo nguồn trả nợ bền vững."
            ),
            primary_product=None,
            vpbank_alternative=None,
            blended_plan=BlendedFacilityPlan(is_blended=False),
            eligible_products=[],
            rejected_products=[],
            repayment_source=(
                "Chưa có nguồn trả nợ tự thanh toán; cần tái cấu trúc giá cước / cắt giảm 10% chi phí vận hành."
            ),
            merged_document_checklist=[],
            use_of_funds_draft="Không đề xuất giải ngân mới theo nguyên tắc bảo vệ khách hàng (R-19).",
        ),
    },
    "SME1338": {
        "demo_label": "Ca 4 — Hộ kinh doanh Khẩn 2 ngày & TT 29/2026 (Hộ kinh doanh An Đạt)",
        "summary": {
            "sme_id": "SME1338",
            "ten_doanh_nghiep": "Hộ kinh doanh An Đạt",
            "loai_hinh": "Hộ kinh doanh",
            "ma_nganh": "dich_vu_b2b",
            "nganh": "Dịch vụ B2B",
            "pham_vi_tu_van": "chi_vpbank",
            "so_nam_hoat_dong": 2,
            "so_thang_hoat_dong": 30,
            "doanh_thu_12_thang_vnd": 1_764_220_000,
            "loi_nhuan_gop_pct": 0.5219,
            "chi_phi_van_hanh_tren_doanh_thu": 0.2272,
            "tien_kha_dung_vnd": 45_034_000,
            "nhom_no_cic": 1,
            "no_qua_han": 0,
            "ngan_hang_chinh": "VPBank",
            "han_muc_chua_dung_vnd": 2_241_000,
            "loai_tsbd": "khong",
            "gia_tri_tsbd_vnd": 0,
            "co_hoa_don_dien_tu": 1,
            "ngay_chi_trong_yeu": "2026-12-05",
            "missing_docs_count": 2,
            "ar_overdue_vnd": 0,
            "reference_date": "2026-12-03",
        },
        "gap": GapMetrics(
            safety_buffer_vnd=30_000_000,
            min_26w_bal_vnd=-337_999_000,
            min_26w_week=1,
            first_neg_week=1,
            first_below_buffer_week=1,
            factual_deficit_26w_vnd=337_999_000,
            need_with_buffer_26w_vnd=368_000_000,
            recovery_week=4,
            persistent_gap_flag=False,
        ),
        "disbursement_days": 3,
        "days_until_need_date": 2,
        "ml_signals": MLSignals(
            model_status="contract_mock",
            seasonal_overlay=SeasonalOverlaySignal(
                hidden_gap_detected=False,
                hidden_gap_weeks=[],
                peak_to_trough_drop_pct=-6.5,
                summary_vi="Thiếu hụt tập trung ngay tuần 1 do lịch chi 05/12, phục hồi nhanh từ tuần 4.",
            ),
            alt_credit_risk=AltCreditRiskSignal(
                risk_score=0.22,
                risk_tier="LOW",
                priority_rank_pct=81.0,
                uses_cic_or_bctc=False,
                top_shap_factors=[
                    ShapFactor(
                        feature="gross_margin_buffer",
                        label_vi="Biên lợi nhuận dịch vụ B2B rất cao (52,19% vs OpEx 22,72%)",
                        impact=-0.19,
                        direction="reduces_risk",
                    ),
                    ShapFactor(
                        feature="einvoice_history_months",
                        label_vi="Có hóa đơn điện tử đều 30 tháng hoạt động",
                        impact=-0.11,
                        direction="reduces_risk",
                    ),
                ],
            ),
            anomaly_detector=AnomalySignal(
                is_anomaly=False,
                anomaly_score=0.11,
                flags=["SLA_URGENT_2_DAYS"],
                summary_vi="Cảnh báo tiến độ: ngày chi trọng yếu 2026-12-05 chỉ còn 2 ngày (cần xác nhận SLA).",
            ),
        ),
        "decision": DecisionPackage(
            recommendation_type=RecommendationTypeEnum.FINANCE,
            headline_vi="Tài trợ nhanh 368 triệu VND qua Gói VPBank Hộ kinh doanh (P-VPB-HKD)",
            rationale_vi=(
                "HKD doanh thu 1,764 tỷ/năm có hóa đơn điện tử, biên gộp 52,19%, thiếu hụt 368 triệu ngay "
                "tuần 1. Khoản vay ≤ 400 triệu VND nhưng mục đích kinh doanh nên vẫn lập dự thảo phương án "
                "sử dụng vốn rút gọn theo Điều 102(1) Luật TCTD 32/2024 (không áp miễn đời sống TT 29/2026)."
            ),
            primary_product=ProductOption(
                product_id="P-VPB-HKD",
                provider="VPBank",
                product_name="VPBank Hộ kinh doanh Tín chấp Hóa đơn điện tử",
                eligible=True,
                recommended_limit_vnd=368_000_000,
                interest_rate_pct=12.0,
                disbursement_days=3,
                coverage_pct=100.0,
                notes="Phù hợp HKD không TSĐB có hóa đơn điện tử; lưu ý SLA 3 ngày > hạn chi 2 ngày.",
            ),
            vpbank_alternative=None,
            blended_plan=BlendedFacilityPlan(
                is_blended=False,
                facilities=[
                    {"product_id": "P-VPB-HKD", "amount_vnd": 368_000_000, "share_pct": 100.0}
                ],
                total_covered_vnd=368_000_000,
                estimated_interest_cost_vnd=11_040_000,
            ),
            eligible_products=[],
            rejected_products=[],
            repayment_source="Doanh thu dịch vụ B2B tuần 2–4 (số dư hồi phục vượt đệm an toàn từ tuần 4).",
            merged_document_checklist=[
                ChecklistItem(
                    item_code="DOC-EINV",
                    title_vi="Dữ liệu hóa đơn điện tử & sao kê tài khoản 12 tháng",
                    source_product_id="P-VPB-HKD",
                    status="available",
                ),
                ChecklistItem(
                    item_code="DOC-UOF-SHORT",
                    title_vi="Dự thảo Phương án sử dụng vốn & nguồn trả nợ (Điều 102(1) Luật 32/2024)",
                    source_product_id="P-VPB-HKD",
                    status="missing",
                ),
                ChecklistItem(
                    item_code="DOC-CIC-C2",
                    title_vi="Ủy quyền tra cứu CIC qua e-KYC / chữ ký số (Gate C2)",
                    source_product_id="P-VPB-HKD",
                    status="missing",
                ),
            ],
            use_of_funds_draft=(
                "Thanh toán chi phí vận hành & hợp đồng dịch vụ B2B đến hạn ngày 05/12/2026 "
                "(368 triệu VND), trả nợ từ dòng thu dịch vụ B2B trong 4 tuần kế tiếp."
            ),
        ),
    },
}


def _synthesize_26w_curve(spec: dict[str, Any]) -> list[WeeklyCashflowPoint]:
    """Generate clean deterministic 26-week curve matching verified SQLite min balance & week."""
    gap: GapMetrics = spec["gap"]
    summary = spec["summary"]
    safety = gap.safety_buffer_vnd
    min_bal = gap.min_26w_bal_vnd
    min_week = gap.min_26w_week
    opening = int(summary["tien_kha_dung_vnd"])
    base_weekly_rev = int(summary["doanh_thu_12_thang_vnd"] // 52)

    points: list[WeeklyCashflowPoint] = []
    prev_bal = opening
    for w in range(1, 27):
        if w < min_week:
            target_bal = int(opening + (min_bal - opening) * (w / max(1, min_week)))
        elif w == min_week:
            target_bal = min_bal
        elif gap.recovery_week is None:
            # Structural deficit (SME0007): monotonically worsens toward min_bal at week 26
            target_bal = int(opening + (min_bal - opening) * (w / 26))
        else:
            rec_w = gap.recovery_week
            if w <= rec_w:
                progress = (w - min_week) / max(1, rec_w - min_week)
                target_bal = int(min_bal + (safety * 1.4 - min_bal) * progress)
            else:
                target_bal = int(safety * (1.4 + 0.08 * (w - rec_w)))

        net = target_bal - prev_bal
        thu = base_weekly_rev
        chi = max(0, thu - net)
        if thu - chi != net:
            thu = chi + net
        overlay = int(target_bal * (0.94 if 5 <= w <= 8 else 1.0))
        spread = max(15_000_000, abs(target_bal) // 10)
        points.append(
            WeeklyCashflowPoint(
                tuan=w,
                thu_ky_vong_vnd=thu,
                chi_ky_vong_vnd=chi,
                so_du_cuoi_vnd=target_bal,
                safety_buffer_vnd=safety,
                ml_seasonal_overlay_vnd=overlay,
                cfar_p50_vnd=target_bal,
                cfar_p90_vnd=target_bal - spread,
                cfar_p95_vnd=target_bal - int(spread * 1.35),
            )
        )
        prev_bal = target_bal
    return points


def load_26w_cashflow(sme_id: str) -> list[WeeklyCashflowPoint]:
    """Load real 26-week rows from SQLite when present; fallback to verified demo curves."""
    spec = DEMO_CASE_SPECS[sme_id]
    safety = spec["gap"].safety_buffer_vnd
    if DB_PATH.exists():
        conn = sqlite3.connect(DB_PATH)
        try:
            rows = conn.execute(
                """
                SELECT CAST(tuan AS INTEGER) AS tuan,
                       CAST(thu_ky_vong_vnd AS INTEGER) AS thu,
                       CAST(chi_ky_vong_vnd AS INTEGER) AS chi,
                       CAST(so_du_cuoi_vnd AS INTEGER) AS bal
                FROM weekly_cashflow_forecast
                WHERE sme_id = ?
                ORDER BY CAST(tuan AS INTEGER) ASC
                """,
                (sme_id,),
            ).fetchall()
            if len(rows) == 26:
                points: list[WeeklyCashflowPoint] = []
                for tuan, thu, chi, bal in rows:
                    overlay = int(bal * (0.94 if 5 <= tuan <= 8 else 1.0))
                    spread = max(15_000_000, abs(bal) // 10)
                    points.append(
                        WeeklyCashflowPoint(
                            tuan=tuan,
                            thu_ky_vong_vnd=thu,
                            chi_ky_vong_vnd=chi,
                            so_du_cuoi_vnd=bal,
                            safety_buffer_vnd=safety,
                            ml_seasonal_overlay_vnd=overlay,
                            cfar_p50_vnd=bal,
                            cfar_p90_vnd=bal - spread,
                            cfar_p95_vnd=bal - int(spread * 1.35),
                        )
                    )
                return points
        finally:
            conn.close()
    return _synthesize_26w_curve(spec)


def compute_input_fingerprint(sme_id: str, scenario_payload: dict[str, Any] | None = None) -> str:
    spec = DEMO_CASE_SPECS[sme_id]
    canonical = {
        "sme_id": sme_id,
        "summary": spec["summary"],
        "gap": spec["gap"].model_dump(),
        "scenario": scenario_payload or {},
    }
    encoded = json.dumps(canonical, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
