import rawCases from "../../../scripts/cases.json";
import type { AnalyzeResponse, WeeklyCashflowPoint } from "../../api/cashcompassApi";
import { examples } from "../simulation/examples";
import { samples } from "../advice/samples";

export type DemoCaseId = "SME0009" | "SME1091" | "SME0007" | "SME1338";
export type PersonaMode = "hkd_owner" | "credit_reviewer";

declare global {
  interface Window {
    cashCompassSamples?: Record<string, AnalyzeResponse>;
  }
}

export const USE_MOCK =
  location.protocol === "file:" || import.meta.env.VITE_USE_MOCK !== "false";

const BASE_CASES = (
  location.protocol === "file:" && window.cashCompassSamples
    ? window.cashCompassSamples
    : (rawCases as unknown as Record<string, AnalyzeResponse>)
) as Record<string, AnalyzeResponse>;

export const DEMO_CASE_IDS: DemoCaseId[] = [
  "SME1338",
  "SME0007",
  "SME0009",
  "SME1091",
];

export const MASKED_NAMES: Record<DemoCaseId, { vi: string; en: string; segment: string }> = {
  SME1338: {
    vi: "Hộ kinh doanh A*** Đ***",
    en: "Household Business A*** D***",
    segment: "HKD · Bán lẻ / Vật tư",
  },
  SME0007: {
    vi: "Công ty TNHH Vận tải H*** M***",
    en: "H*** M*** Transport Co., Ltd.",
    segment: "SME · Vận tải",
  },
  SME0009: {
    vi: "Công ty TNHH TM & DV N*** P***",
    en: "N*** P*** Trading Co., Ltd.",
    segment: "SME · Thương mại",
  },
  SME1091: {
    vi: "Công ty CP SX B*** T***",
    en: "B*** T*** Manufacturing JSC",
    segment: "SME · Sản xuất",
  },
};

export interface HealthFactor {
  code: string;
  labelVi: string;
  labelEn: string;
  weightPct: number;
  score: number;
  noteVi: string;
  noteEn: string;
}

export interface CaseMlMeta {
  lifecycleMode: "cold_start";
  healthScore: number;
  healthTier: "TỐT" | "TRUNG BÌNH" | "CẦN LƯU Ý";
  healthTierEn: "GOOD" | "FAIR" | "WATCH";
  factors: HealthFactor[];
  seasonalShockPct: number;
  seasonalPeakDropPct: number;
  seasonalSummaryVi: string;
  seasonalSummaryEn: string;
  anomalyFlag: boolean;
  anomalySummaryVi: string;
  anomalySummaryEn: string;
  anomalyReasonsVi: string[];
  anomalyReasonsEn: string[];
  anomalyDisclaimerVi: string;
  anomalyDisclaimerEn: string;
}

// D-13 Cold-Start baseline metadata synced to live SQLite backend (458a249 / 0.3.0-agent-ml-live):
// 0 fake labels, 0 PD claims, 0 AUC/hit-rate claims.
export const ML_META: Record<DemoCaseId, CaseMlMeta> = {
  SME1338: {
    lifecycleMode: "cold_start",
    healthScore: 73.6,
    healthTier: "TỐT",
    healthTierEn: "GOOD",
    factors: [
      { code: "RUNWAY", labelVi: "Đệm tiền mặt (Cash Runway)", labelEn: "Cash Runway", weightPct: 35, score: 67, noteVi: "Tiền khả dụng ~1,35 tháng OpEx (áp lực do hóa đơn 05/12)", noteEn: "~1.35 months OpEx (pressure from 05 Dec bill)" },
      { code: "DQ06", labelVi: "Chất lượng sao kê (DQ06)", labelEn: "Statement Quality (DQ06)", weightPct: 30, score: 100, noteVi: "Tiền thu qua tài khoản đạt chuẩn 70–115% doanh thu", noteEn: "Bank inflows match 70–115% of declared revenue" },
      { code: "EINV", labelVi: "Hóa đơn điện tử (NĐ 254/2026)", labelEn: "E-Invoice Coverage (Decree 254/2026)", weightPct: 20, score: 100, noteVi: "Có hóa đơn điện tử hỗ trợ đánh giá dòng tiền thay BCTC", noteEn: "E-invoice active as alternative transparency signal" },
      { code: "STAB", labelVi: "Ổn định dòng tiền quá khứ", labelEn: "Past Cash Stability", weightPct: 15, score: 100, noteVi: "Doanh thu 12 tháng quá khứ ổn định (CV thấp)", noteEn: "Stable 12-month historical revenue (low CV)" },
    ],
    seasonalShockPct: -14.8,
    seasonalPeakDropPct: -14.8,
    seasonalSummaryVi: "Lịch sử 12 tháng ngành dich_vu_b2b giảm −14,8% từ đỉnh (2025-12) xuống đáy (2026-02). Chỉ dùng làm Preset What-If — KHÔNG ghi đè baseline B(k).",
    seasonalSummaryEn: "12-month historical dich_vu_b2b profile drops −14.8% (Dec 2025 → Feb 2026). What-If preset only — never overwrites baseline B(k).",
    anomalyFlag: true,
    anomalySummaryVi: "Cờ rà soát (median/MAD thuần quá khứ): phát hiện giao dịch rút vốn chủ cần RM xác minh mục đích với khách hàng trước khi trình duyệt.",
    anomalySummaryEn: "Review flag (past-only median/MAD): owner withdrawal detected on past statements; RM should verify purpose before submission.",
    anomalyReasonsVi: [
      "Sao kê quá khứ ghi nhận 1 giao dịch rút vốn chủ (tổng 0,26 tỷ VND, bằng 14,99% doanh thu năm; lần lớn nhất 1,80x doanh thu tháng).",
    ],
    anomalyReasonsEn: [
      "Past statements show 1 owner withdrawal (VND 0.26bn, 14.99% of annual revenue; max single draw 1.80x monthly revenue).",
    ],
    anomalyDisclaimerVi: "Chỉ báo khám phá từ dữ liệu quá khứ, không phải kết luận gian lận hay từ chối vay.",
    anomalyDisclaimerEn: "Exploratory past-only signal, not a fraud finding or credit rejection.",
  },
  SME0007: {
    lifecycleMode: "cold_start",
    healthScore: 57.0,
    healthTier: "TRUNG BÌNH",
    healthTierEn: "FAIR",
    factors: [
      { code: "RUNWAY", labelVi: "Đệm tiền mặt (Cash Runway)", labelEn: "Cash Runway", weightPct: 35, score: 20, noteVi: "Đệm tiền mặt mỏng; lỗ cấu trúc R-19 xét riêng tại Core Engine", noteEn: "Thin cash runway; R-19 structural loss checked separately by Core Engine" },
      { code: "DQ06", labelVi: "Chất lượng sao kê (DQ06)", labelEn: "Statement Quality (DQ06)", weightPct: 30, score: 100, noteVi: "Đủ lịch sử sao kê đối chiếu chi phí vận hành", noteEn: "Sufficient statement history to verify OpEx" },
      { code: "EINV", labelVi: "Hóa đơn điện tử (NĐ 254/2026)", labelEn: "E-Invoice Coverage (Decree 254/2026)", weightPct: 20, score: 100, noteVi: "Có hóa đơn điện tử (không thay thế biên lợi nhuận gộp dương)", noteEn: "E-invoice active (does not offset negative operating margin)" },
      { code: "STAB", labelVi: "Ổn định dòng tiền quá khứ", labelEn: "Past Cash Stability", weightPct: 15, score: 100, noteVi: "Biến động doanh thu 12 tháng thấp; vấn đề cốt lõi là GM 15,24% < OpEx 25,14%", noteEn: "Low 12m revenue dispersion; core issue is GM 15.24% < OpEx 25.14%" },
    ],
    seasonalShockPct: -14.8,
    seasonalPeakDropPct: -14.8,
    seasonalSummaryVi: "Lịch sử 12 tháng ngành logistics giảm −14,8% từ đỉnh (2025-12) xuống đáy (2026-02). Chỉ dùng làm Preset kiểm tra áp lực — KHÔNG ghi đè B(k) hay quy tắc R-19.",
    seasonalSummaryEn: "12-month historical logistics trough drops −14.8% (Dec 2025 → Feb 2026). Used as stress preset only — never overrides B(k) or R-19.",
    anomalyFlag: false,
    anomalySummaryVi: "Chưa ghi nhận tín hiệu bất thường trên sao kê 12 tháng quá khứ (median/MAD). Chặn vay đến từ quy tắc tất định R-19, không phải cờ ML.",
    anomalySummaryEn: "No past-only anomaly flag (median/MAD). Credit block comes from deterministic R-19, not ML.",
    anomalyReasonsVi: [],
    anomalyReasonsEn: [],
    anomalyDisclaimerVi: "Chỉ báo khám phá từ dữ liệu quá khứ (exploratory, chưa tính hit-rate ở Vòng 2), không dùng để tự động từ chối tín dụng.",
    anomalyDisclaimerEn: "Exploratory past-only flag (no Round 2 hit-rate claimed); never used as an automatic credit denial.",
  },
  SME0009: {
    lifecycleMode: "cold_start",
    healthScore: 66.1,
    healthTier: "TRUNG BÌNH",
    healthTierEn: "FAIR",
    factors: [
      { code: "RUNWAY", labelVi: "Đệm tiền mặt (Cash Runway)", labelEn: "Cash Runway", weightPct: 35, score: 46, noteVi: "Thiếu hụt ngắn hạn tuần 4 do nhập hàng theo đơn", noteEn: "Short-term dip at W4 from inventory build-up" },
      { code: "DQ06", labelVi: "Chất lượng sao kê (DQ06)", labelEn: "Statement Quality (DQ06)", weightPct: 30, score: 100, noteVi: "Dữ liệu sao kê 12 tháng nhất quán đạt chuẩn DQ06", noteEn: "Consistent 12-month statements passing DQ06" },
      { code: "EINV", labelVi: "Hóa đơn điện tử (NĐ 254/2026)", labelEn: "E-Invoice Coverage (Decree 254/2026)", weightPct: 20, score: 100, noteVi: "Có hóa đơn điện tử hỗ trợ đối chiếu doanh thu", noteEn: "E-invoice active supporting revenue verification" },
      { code: "STAB", labelVi: "Ổn định dòng tiền quá khứ", labelEn: "Past Cash Stability", weightPct: 15, score: 100, noteVi: "Doanh thu 12 tháng quá khứ ổn định (CV thấp)", noteEn: "Stable 12-month historical revenue (low CV)" },
    ],
    seasonalShockPct: -14.8,
    seasonalPeakDropPct: -14.8,
    seasonalSummaryVi: "Lịch sử 12 tháng ngành phan_phoi_fmcg giảm −14,8% từ đỉnh (2025-12) xuống đáy (2026-02). Bật Preset What-If để thử độ nhạy — baseline B(k) giữ nguyên.",
    seasonalSummaryEn: "12-month historical phan_phoi_fmcg dip of −14.8% (Dec 2025 → Feb 2026). Toggle What-If preset to test headroom — baseline B(k) stays unchanged.",
    anomalyFlag: false,
    anomalySummaryVi: "Chưa ghi nhận tín hiệu bất thường trên sao kê 12 tháng quá khứ (median/MAD).",
    anomalySummaryEn: "No past-only transaction anomaly detected (median/MAD).",
    anomalyReasonsVi: [],
    anomalyReasonsEn: [],
    anomalyDisclaimerVi: "Chỉ báo khám phá thuần quá khứ, không phải kết quả thẩm định.",
    anomalyDisclaimerEn: "Exploratory past-only indicator, not a credit appraisal.",
  },
  SME1091: {
    lifecycleMode: "cold_start",
    healthScore: 66.1,
    healthTier: "TRUNG BÌNH",
    healthTierEn: "FAIR",
    factors: [
      { code: "RUNWAY", labelVi: "Đệm tiền mặt (Cash Runway)", labelEn: "Cash Runway", weightPct: 35, score: 46, noteVi: "Phụ thuộc tiến độ thu hóa đơn lớn AR-SME1091-0061", noteEn: "Sensitive to collection timing of AR-SME1091-0061" },
      { code: "DQ06", labelVi: "Chất lượng sao kê (DQ06)", labelEn: "Statement Quality (DQ06)", weightPct: 30, score: 100, noteVi: "Lịch sử sao kê 12 tháng đạt chuẩn DQ06", noteEn: "Clean 12-month statements passing DQ06" },
      { code: "EINV", labelVi: "Hóa đơn điện tử (NĐ 254/2026)", labelEn: "E-Invoice Coverage (Decree 254/2026)", weightPct: 20, score: 100, noteVi: "AR-SME1091-0061 (5,519 tỷ) có hóa đơn điện tử rõ ràng", noteEn: "AR-SME1091-0061 (5.519bn) backed by e-invoice" },
      { code: "STAB", labelVi: "Ổn định dòng tiền quá khứ", labelEn: "Past Cash Stability", weightPct: 15, score: 100, noteVi: "Doanh thu 12 tháng quá khứ ổn định (CV thấp)", noteEn: "Stable 12-month historical revenue (low CV)" },
    ],
    seasonalShockPct: -14.8,
    seasonalPeakDropPct: -14.8,
    seasonalSummaryVi: "Lịch sử 12 tháng ngành co_khi giảm −14,8% từ đỉnh (2025-12) xuống đáy (2026-02). Dùng làm Preset What-If — không tự động sửa B(k).",
    seasonalSummaryEn: "12-month historical co_khi dip of −14.8% (Dec 2025 → Feb 2026). Available as a What-If preset without altering baseline B(k).",
    anomalyFlag: false,
    anomalySummaryVi: "Chưa ghi nhận tín hiệu bất thường trên sao kê 12 tháng quá khứ (median/MAD).",
    anomalySummaryEn: "No past-only transaction anomaly detected (median/MAD).",
    anomalyReasonsVi: [],
    anomalyReasonsEn: [],
    anomalyDisclaimerVi: "Chỉ báo khám phá từ dữ liệu quá khứ, không phải kết luận gian lận hay từ chối vay.",
    anomalyDisclaimerEn: "Exploratory past-only signal, not a fraud finding or credit rejection.",
  },
};

export interface Sf03EvidenceState {
  hasHold: boolean;
  headlineVi: string;
  headlineEn: string;
  itemsVi: string[];
  itemsEn: string[];
}

export const SF03_EVIDENCE: Record<DemoCaseId, Sf03EvidenceState> = {
  SME1338: {
    hasHold: true,
    headlineVi: "SF-03 · Đang tạm giữ kết quả trình duyệt do thiếu bằng chứng nguồn trả",
    headlineEn: "SF-03 · Release held pending repayment evidence verification",
    itemsVi: [
      "AR-SME1338-0054 (51,986 triệu) chưa có xác nhận thanh toán từ bên mua",
      "Thiếu Giấy chứng nhận ĐK HKD và Giấy ủy quyền tra cứu CIC (C1)",
      "Chưa xác minh nguồn trả cho phần chênh 320,745 triệu (r19b_flag=False — hồi phục tuần 4; đang chờ chứng từ HKD/CIC & kiểm tra SLA 2 ngày)",
    ],
    itemsEn: [
      "AR-SME1338-0054 (VND 51.986m) lacks buyer payment confirmation",
      "Missing Household Business registration & CIC authorization (C1)",
      "Unverified repayment source for VND 320.745m shortfall (r19b_flag=False — recovers W4; awaiting HKD/CIC docs & 2-day SLA check)",
    ],
  },
  SME1091: {
    hasHold: true,
    headlineVi: "SF-03 · Cần xác nhận ngày thanh toán thực tế với bên mua trước khi trình",
    headlineEn: "SF-03 · Confirm actual buyer payment date before submission",
    itemsVi: [
      "Đối chiếu ngày thu AR-SME1091-0061 (5,519 tỷ) dự kiến 11/02/2027",
      "Không tính trùng cùng hóa đơn cho cả chiết khấu thu sớm lẫn bao thanh toán",
    ],
    itemsEn: [
      "Verify AR-SME1091-0061 (VND 5.519bn) expected date 11 Feb 2027",
      "Never double-count the invoice across early collection and factoring",
    ],
  },
  SME0009: {
    hasHold: false,
    headlineVi: "SF-03 · Chứng từ đầu vào cơ bản đạt chuẩn rà soát",
    headlineEn: "SF-03 · Core input evidence ready for review",
    itemsVi: ["Bổ sung biên bản xác nhận đơn hàng & hồ sơ CIC C1 trước bước BF-09"],
    itemsEn: ["Attach order confirmation & CIC C1 consent prior to BF-09"],
  },
  SME0007: {
    hasHold: true,
    headlineVi: "SF-03 · Đã kích hoạt chặn vay R-19 — cần đối soát công nợ quá hạn trước khi đánh giá lại",
    headlineEn: "SF-03 · R-19 structural block active — reconcile overdue AR before reassessing",
    itemsVi: [
      "Cần đối chiếu 192,864 triệu phải thu quá hạn",
      "Cần cập nhật bảng giá cước và kế hoạch cắt giảm OpEx từ 25,14%",
    ],
    itemsEn: [
      "Reconcile VND 192.864m overdue receivables",
      "Review freight pricing and plan to cut OpEx below 25.14%",
    ],
  },
};

export interface AppendixARule {
  code: string;
  titleVi: string;
  titleEn: string;
  status: "PASS" | "FAIL" | "WARN";
  detailVi: string;
  detailEn: string;
}

export const APPENDIX_A_RULES: Record<DemoCaseId, AppendixARule[]> = {
  SME0009: [
    { code: "A1", titleVi: "Phạm vi tư vấn", titleEn: "Advisory scope", status: "PASS", detailVi: "Thị trường (so sánh kèm VPBank Alternative P-VPB-REV)", detailEn: "Market scope (includes VPBank Alternative P-VPB-REV)" },
    { code: "A2", titleVi: "Nhóm nợ CIC", titleEn: "CIC group", status: "PASS", detailVi: "Nhóm 1 — đạt điều kiện tín dụng", detailEn: "Group 1 — eligible" },
    { code: "A3", titleVi: "Thời gian hoạt động", titleEn: "Operating tenure", status: "PASS", detailVi: "Đạt chuẩn tối thiểu >= 12 tháng", detailEn: "Meets >= 12 months minimum" },
    { code: "A4", titleVi: "Tài sản bảo đảm", titleEn: "Collateral", status: "PASS", detailVi: "Phù hợp cơ cấu sản phẩm đề xuất", detailEn: "Matches proposed facility" },
    { code: "A5", titleVi: "Hạn mức theo nhu cầu", titleEn: "Need-based limit", status: "PASS", detailVi: "Khớp nhu cầu kèm dự phòng 5,306 tỷ", detailEn: "Covers VND 5.306bn need incl. buffer" },
    { code: "A6", titleVi: "Khả năng giải ngân đúng hạn", titleEn: "Disbursement SLA", status: "PASS", detailVi: "Thời gian giải ngân <= ngày cần vốn", detailEn: "Lead time fits need date" },
    { code: "A7", titleVi: "Mục đích vốn hợp pháp (TT 39)", titleEn: "Eligible purpose (Circ. 39)", status: "PASS", detailVi: "Bổ sung hàng tồn kho theo đơn hàng", detailEn: "Inventory build-up for confirmed orders" },
    { code: "A8", titleVi: "Không lỗ cấu trúc (R-19)", titleEn: "No structural loss (R-19)", status: "PASS", detailVi: "Biên lợi nhuận dương, dòng tiền hồi phục", detailEn: "Positive margin, cash recovers" },
    { code: "A9", titleVi: "Không trùng hóa đơn tài trợ", titleEn: "No double financing", status: "PASS", detailVi: "Đã kiểm tra danh sách hóa đơn liên kết", detailEn: "Checked against pledged invoice list" },
    { code: "A10", titleVi: "Hồ sơ & nguồn trả", titleEn: "Evidence & repayment", status: "WARN", detailVi: "Cần hoàn tất xác nhận nguồn trả trước khi trình Checker", detailEn: "Verify repayment source prior to Checker gate" },
  ],
  SME1091: [
    { code: "A1", titleVi: "Phạm vi tư vấn", titleEn: "Advisory scope", status: "PASS", detailVi: "Chỉ VPBank (bao thanh toán / vốn lưu động)", detailEn: "VPBank only (factoring / working capital)" },
    { code: "A2", titleVi: "Nhóm nợ CIC", titleEn: "CIC group", status: "PASS", detailVi: "Nhóm 2 — đủ điều kiện có kiểm soát bao thanh toán", detailEn: "Group 2 — conditionally eligible for factoring" },
    { code: "A3", titleVi: "Thời gian hoạt động", titleEn: "Operating tenure", status: "PASS", detailVi: "Đạt chuẩn tối thiểu >= 12 tháng", detailEn: "Meets >= 12 months minimum" },
    { code: "A4", titleVi: "Tài sản bảo đảm", titleEn: "Collateral", status: "PASS", detailVi: "Không TSBĐ cứng; bảo đảm bằng quyền đòi nợ AR", detailEn: "No hard collateral; backed by AR invoice" },
    { code: "A5", titleVi: "Hạn mức theo hóa đơn", titleEn: "Invoice-capped limit", status: "PASS", detailVi: "AR-SME1091-0061 = 5,519 tỷ >= nhu cầu 4,035 tỷ", detailEn: "AR-SME1091-0061 (5.519bn) >= VND 4.035bn need" },
    { code: "A6", titleVi: "Khả năng giải ngân đúng hạn", titleEn: "Disbursement SLA", status: "PASS", detailVi: "Giải ngân kịp trước ngày 19/12/2026", detailEn: "Lead time fits 19 Dec 2026" },
    { code: "A7", titleVi: "Mục đích vốn hợp pháp (TT 39)", titleEn: "Eligible purpose (Circ. 39)", status: "PASS", detailVi: "Tài trợ vốn lưu động ngắn hạn theo hóa đơn", detailEn: "Short-term working capital against invoice" },
    { code: "A8", titleVi: "Không lỗ cấu trúc (R-19)", titleEn: "No structural loss (R-19)", status: "PASS", detailVi: "Hoạt động kinh doanh lõi tạo thặng dư", detailEn: "Core operations remain profitable" },
    { code: "A9", titleVi: "Không trùng hóa đơn tài trợ", titleEn: "No double financing", status: "WARN", detailVi: "Không ghép chung chiết khấu thu sớm + bao thanh toán cùng 1 HĐ", detailEn: "Do not combine early collection + factoring on same AR" },
    { code: "A10", titleVi: "Hồ sơ & nguồn trả", titleEn: "Evidence & repayment", status: "WARN", detailVi: "Chờ xác nhận ngày trả 11/02/2027 từ bên mua", detailEn: "Awaiting buyer confirmation of 11 Feb 2027 payment" },
  ],
  SME0007: [
    { code: "A1", titleVi: "Phạm vi tư vấn", titleEn: "Advisory scope", status: "PASS", detailVi: "Thị trường", detailEn: "Market scope" },
    { code: "A2", titleVi: "Nhóm nợ CIC", titleEn: "CIC group", status: "PASS", detailVi: "Nhóm 1 — nhưng không thay thế năng lực trả nợ", detailEn: "Group 1 — does not replace repayment capacity" },
    { code: "A3", titleVi: "Thời gian hoạt động", titleEn: "Operating tenure", status: "PASS", detailVi: "Đạt chuẩn tối thiểu", detailEn: "Meets minimum tenure" },
    { code: "A4", titleVi: "Tài sản bảo đảm", titleEn: "Collateral", status: "WARN", detailVi: "Có TSBĐ nhưng TSBĐ không tạo dòng tiền trả nợ", detailEn: "Collateral exists but generates no operating cash" },
    { code: "A5", titleVi: "Hạn mức theo nhu cầu", titleEn: "Need-based limit", status: "FAIL", detailVi: "Vay thêm làm tăng lỗ cuối Tuần 26 (−3,077 → −3,250 tỷ)", detailEn: "Borrowing worsens W26 balance (−3.077 → −3.250bn)" },
    { code: "A6", titleVi: "Khả năng giải ngân đúng hạn", titleEn: "Disbursement SLA", status: "PASS", detailVi: "Không áp dụng vì chặn R-19", detailEn: "N/A due to R-19 block" },
    { code: "A7", titleVi: "Mục đích vốn hợp pháp (TT 39)", titleEn: "Eligible purpose (Circ. 39)", status: "FAIL", detailVi: "Không tài trợ để bù lỗ vận hành kéo dài", detailEn: "Cannot finance recurring operating losses" },
    { code: "A8", titleVi: "Không lỗ cấu trúc (R-19)", titleEn: "No structural loss (R-19)", status: "FAIL", detailVi: "Biên gộp 15,24% < OpEx 25,14% — CHẶN CỨNG DO_NOT_BORROW", detailEn: "Gross margin 15.24% < OpEx 25.14% — HARD BLOCK" },
    { code: "A9", titleVi: "Không trùng hóa đơn tài trợ", titleEn: "No double financing", status: "PASS", detailVi: "Không phát sinh đề xuất vay", detailEn: "No financing facility proposed" },
    { code: "A10", titleVi: "Hồ sơ & nguồn trả", titleEn: "Evidence & repayment", status: "FAIL", detailVi: "Không chứng minh được nguồn trả nợ từ HĐKD", detailEn: "No verifiable operating repayment source" },
  ],
  SME1338: [
    { code: "A1", titleVi: "Phạm vi tư vấn", titleEn: "Advisory scope", status: "PASS", detailVi: "Chỉ VPBank (P-VPB-OD-HDDT, trần 500 triệu)", detailEn: "VPBank only (P-VPB-OD-HDDT, cap VND 500m)" },
    { code: "A2", titleVi: "Nhóm nợ CIC", titleEn: "CIC group", status: "WARN", detailVi: "Chờ Giấy ủy quyền tra cứu CIC (C1)", detailEn: "Awaiting CIC authorization (C1)" },
    { code: "A3", titleVi: "Thời gian hoạt động", titleEn: "Operating tenure", status: "PASS", detailVi: "Hộ kinh doanh đủ thời gian tham chiếu", detailEn: "Household business meets reference tenure" },
    { code: "A4", titleVi: "Tài sản bảo đảm", titleEn: "Collateral", status: "PASS", detailVi: "Thấu chi tín chấp dựa trên hóa đơn điện tử", detailEn: "Unsecured e-invoice overdraft" },
    { code: "A5", titleVi: "Hạn mức theo nhu cầu", titleEn: "Need-based limit", status: "PASS", detailVi: "368 triệu <= trần 500 triệu P-VPB-OD-HDDT", detailEn: "VND 368m <= VND 500m cap" },
    { code: "A6", titleVi: "Khả năng giải ngân đúng hạn", titleEn: "Disbursement SLA", status: "WARN", detailVi: "03/12 + 2 ngày = 05/12 (slack = 0 ngày). Trễ 1 ngày → KHÓA 409", detailEn: "03 Dec + 2d = 05 Dec (0d slack). 04 Dec → HARD BLOCK 409" },
    { code: "A7", titleVi: "Mục đích vốn hợp pháp (TT 39)", titleEn: "Eligible purpose (Circ. 39)", status: "PASS", detailVi: "Thanh toán AP-SME1338-0037 (383,94 triệu)", detailEn: "Pay supplier bill AP-SME1338-0037 (VND 383.94m)" },
    { code: "A8", titleVi: "Không lỗ cấu trúc (R-19)", titleEn: "No structural loss (R-19)", status: "PASS", detailVi: "Không kích hoạt R-19; hồi phục dòng tiền ở tuần 4 (r19b_flag=False)", detailEn: "R-19 not triggered; cashflow recovers at W4 (r19b_flag=False)" },
    { code: "A9", titleVi: "Không trùng hóa đơn tài trợ", titleEn: "No double financing", status: "PASS", detailVi: "Hóa đơn đầu ra riêng biệt", detailEn: "Distinct invoice record" },
    { code: "A10", titleVi: "Hồ sơ & nguồn trả", titleEn: "Evidence & repayment", status: "FAIL", detailVi: "Thiếu ĐK HKD/CIC & AR-SME1338-0054 chưa xác nhận (chênh 320,745 triệu nguồn trả)", detailEn: "Missing HKD reg/CIC & unconfirmed AR-SME1338-0054 (VND 320.745m repayment gap)" },
  ],
};

export interface CaseListSummary {
  id: DemoCaseId;
  maskedNameVi: string;
  maskedNameEn: string;
  segment: string;
  scope: "market" | "vpbank";
  due: string;
  daysLeft: number;
  need: number;
  loan: number;
  outcome: string;
  r19b: boolean;
  healthScore: number;
  anomalyFlag: boolean;
  sf03Hold: boolean;
}

export function getPortfolioCases(): CaseListSummary[] {
  const baseDate = Date.parse("2026-12-03");
  return DEMO_CASE_IDS.map((id) => {
    const sample = samples[id];
    const base = BASE_CASES[id];
    const dueIso = sample.due.split("/").reverse().join("-");
    const daysLeft = Math.round((Date.parse(dueIso) - baseDate) / 86400000);
    return {
      id,
      maskedNameVi: MASKED_NAMES[id].vi,
      maskedNameEn: MASKED_NAMES[id].en,
      segment: MASKED_NAMES[id].segment,
      scope: sample.scope as "market" | "vpbank",
      due: sample.due,
      daysLeft,
      need: sample.need,
      loan: sample.loan,
      outcome: base?.decision?.recommendation_type ?? (sample.loan === 0 ? "DO_NOT_BORROW_STRUCTURAL" : "FINANCE"),
      r19b: !!sample.repaymentBlocked,
      healthScore: ML_META[id].healthScore,
      anomalyFlag: ML_META[id].anomalyFlag,
      sf03Hold: SF03_EVIDENCE[id].hasHold,
    };
  }).sort((a, b) => a.daysLeft - b.daysLeft);
}

/**
 * Return case analysis with D-13 Cold-Start ML signals and strict role-based redaction.
 * CRITICAL: break_even_rate_pct (e.g. 9.77% on SME0009) MUST be hidden when role === "sme".
 */
export function getMockAnalysis(
  id: string,
  role: "rm" | "sme" | "credit_checker" = "rm",
): AnalyzeResponse | null {
  const raw = BASE_CASES[id];
  if (!raw) return null;
  const meta = ML_META[id as DemoCaseId];
  const cloned = structuredClone(raw);
  cloned.role = role;

  if (cloned.decision && role === "sme") {
    if (cloned.decision.vpbank_alternative) {
      cloned.decision.vpbank_alternative.break_even_rate_pct = null;
      cloned.decision.vpbank_alternative.notes = cloned.decision.vpbank_alternative.notes
        .replace(/9[.,]77\s*%/g, "[ẩn nội bộ RM]");
    }
    if (cloned.decision.primary_product) {
      cloned.decision.primary_product.break_even_rate_pct = null;
    }
    cloned.decision.eligible_products = cloned.decision.eligible_products.map((p) => ({
      ...p,
      break_even_rate_pct: null,
    }));
  }

  if (meta) {
    cloned.ml_signals = {
      model_status: "cold_start_baseline",
      lifecycle_mode: "cold_start",
      gate_reason_vi:
        "Đang chạy Chế độ 1 (Cold-Start) theo D-13 / BRD §9.3C: dữ liệu hiện có 12 tháng lịch sử và 0 nhãn vỡ nợ 90+ DPD độc lập.",
      seasonal_overlay: {
        status: "cold_start",
        hidden_gap_detected: meta.seasonalPeakDropPct <= -12,
        hidden_gap_weeks: meta.seasonalPeakDropPct <= -12 ? [6, 7, 8] : [],
        peak_to_trough_drop_pct: meta.seasonalPeakDropPct,
        summary_vi: meta.seasonalSummaryVi,
      },
      alt_credit_risk: {
        status: "cold_start",
        risk_score: Number((1 - meta.healthScore / 100).toFixed(2)),
        risk_tier:
          meta.healthScore >= 70 ? "LOW" : meta.healthScore >= 45 ? "MEDIUM" : "HIGH",
        cashflow_health_score: meta.healthScore,
        priority_rank_pct: null,
        uses_cic_or_bctc: false,
        top_shap_factors: [],
      },
      anomaly_detector: {
        status: "cold_start",
        is_anomaly: meta.anomalyFlag,
        anomaly_score:
          id === "SME1338" ? 0.513 : id === "SME0009" ? 0.009 : id === "SME0007" ? 0.009 : 0.006,
        flags: meta.anomalyReasonsVi,
        summary_vi: meta.anomalySummaryVi,
        non_accusatory_disclaimer_vi: meta.anomalyDisclaimerVi,
      },
    };
  }
  return cloned;
}

export function computeCfarPoints(
  points: WeeklyCashflowPoint[],
  seasonalShockPct = 0,
): WeeklyCashflowPoint[] {
  return points.map((p, i) => {
    const shockAdj = seasonalShockPct
      ? Math.round((p.thu_ky_vong_vnd * seasonalShockPct) / 100) * Math.min(i + 1, 6) * 0.25
      : 0;
    const spread = Math.max(80_000_000, Math.abs(p.thu_ky_vong_vnd) * 0.08 * Math.sqrt((i + 1) / 4));
    const p50 = Math.round(p.so_du_cuoi_vnd + shockAdj);
    return {
      ...p,
      ml_seasonal_overlay_vnd: Math.round(p.so_du_cuoi_vnd + shockAdj),
      cfar_p50_vnd: p50,
      cfar_p90_vnd: Math.round(p50 - spread),
      cfar_p95_vnd: Math.round(p50 - spread * 1.45),
    };
  });
}

export interface ParsedCallNote {
  rawNote: string;
  isolatedUserInput: true;
  confidenceLabelVi: string;
  confidenceLabelEn: string;
  summaryVi: string;
  summaryEn: string;
  warningsVi: string[];
  warningsEn: string[];
  patch: {
    weeks?: string;
    invoice?: string;
    days?: string;
    bill?: string;
    percent?: string;
    equity?: string;
  };
}

export const CALL_NOTE_SAMPLES: Record<DemoCaseId, { labelVi: string; labelEn: string; text: string }[]> = {
  SME1091: [
    {
      labelVi: "1 HĐ trễ 14 ngày",
      labelEn: "1 AR delayed 14d",
      text: "Trao đổi với kế toán: bên mua báo hóa đơn AR-SME1091-0061 có khả năng trả chậm 14 ngày (2 tuần) so với lịch.",
    },
    {
      labelVi: "Toàn bộ thu trễ 2 tuần",
      labelEn: "All receipts +2w",
      text: "Toàn bộ khách hàng chuỗi bán lẻ giãn thanh toán thêm 2 tuần, doanh thu dự kiến giảm 5%.",
    },
  ],
  SME1338: [
    {
      labelVi: "NCC gia hạn 15 ngày",
      labelEn: "Supplier +15d",
      text: "Nhà cung cấp đồng ý gia hạn hóa đơn AP-SME1338-0037 thêm 15 ngày (đến 20/12/2026) nếu xác nhận đơn.",
    },
    {
      labelVi: "Chủ hộ góp thêm 100tr",
      labelEn: "Owner adds 100m",
      text: "Chủ hộ dự kiến góp thêm 100 triệu tiền mặt từ đầu tuần 1 để giảm áp lực thấu chi.",
    },
  ],
  SME0009: [
    {
      labelVi: "Doanh thu giảm 10%",
      labelEn: "Revenue -10%",
      text: "Kịch bản thận trọng sau cao điểm: doanh thu giảm 10%, đồng thời chủ DN cân nhắc góp thêm 300 triệu.",
    },
  ],
  SME0007: [
    {
      labelVi: "Thu chậm + giảm 15%",
      labelEn: "Delay + -15%",
      text: "Khách hàng trả chậm 2 tuần và giá cước giảm làm doanh thu sụt 15%.",
    },
  ],
};

export function parseMockCallNote(id: string, rawNote: string): ParsedCallNote {
  const norm = rawNote
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replaceAll("đ", "d");
  const sample = examples[id as keyof typeof examples];
  const patch: ParsedCallNote["patch"] = {};
  const foundVi: string[] = [];
  const foundEn: string[] = [];
  const warningsVi: string[] = [
    "Dữ liệu bóc tách từ ghi chú người dùng được cách ly — KHÔNG tự động ghi đè baseline B(k).",
  ];
  const warningsEn: string[] = [
    "User-note parameters are isolated — never automatically overwrite baseline B(k).",
  ];

  // Match invoice ID
  const invMatch = sample?.invoice_id.find((x) => norm.includes(x.id.toLowerCase()));
  if (invMatch) {
    patch.invoice = invMatch.id;
    foundVi.push(`Hóa đơn AR: ${invMatch.id}`);
    foundEn.push(`AR Invoice: ${invMatch.id}`);
  } else if (/1 hoa don|mot hoa don|one invoice|ar-/.test(norm) && sample?.invoice_id[0]) {
    patch.invoice = sample.invoice_id[0].id;
    foundVi.push(`Hóa đơn AR: ${sample.invoice_id[0].id}`);
    foundEn.push(`AR Invoice: ${sample.invoice_id[0].id}`);
  }

  // Match delay weeks/days
  if (/14 ngay|2 tuan|hai tuan|two week/.test(norm)) {
    patch.weeks = "2";
    foundVi.push("Chậm thu: +2 tuần (14 ngày)");
    foundEn.push("Receipt delay: +2 weeks (14 days)");
  } else if (/7 ngay|1 tuan|mot tuan|one week/.test(norm)) {
    patch.weeks = "1";
    foundVi.push("Chậm thu: +1 tuần (7 ngày)");
    foundEn.push("Receipt delay: +1 week (7 days)");
  }

  // Match supplier bill extension
  const billMatch = sample?.bill_id.find((x) => norm.includes(x.id.toLowerCase()));
  if (/gia han|extend|doi han/.test(norm)) {
    if (/15 ngay|fifteen/.test(norm)) {
      patch.days = "15";
      if (billMatch || sample?.bill_id[0]) patch.bill = (billMatch ?? sample.bill_id[0]).id;
      foundVi.push("Gia hạn NCC: +15 ngày");
      foundEn.push("Supplier extension: +15 days");
      warningsVi.push("Cần văn bản/email xác nhận từ nhà cung cấp trước khi trình duyệt.");
      warningsEn.push("Requires written supplier confirmation before submission.");
    } else if (/30 ngay/.test(norm)) {
      patch.days = "30";
      if (billMatch || sample?.bill_id[0]) patch.bill = (billMatch ?? sample.bill_id[0]).id;
      foundVi.push("Gia hạn NCC: +30 ngày");
      foundEn.push("Supplier extension: +30 days");
    } else if (/7 ngay/.test(norm)) {
      patch.days = "7";
      if (billMatch || sample?.bill_id[0]) patch.bill = (billMatch ?? sample.bill_id[0]).id;
      foundVi.push("Gia hạn NCC: +7 ngày");
      foundEn.push("Supplier extension: +7 days");
    }
  }

  // Match revenue shock %
  const pctMatch = /(?:giam|sut|drop|down)\s*(\d{1,2})\s*%/.exec(norm);
  if (pctMatch) {
    const pct = Math.min(30, Number(pctMatch[1]));
    patch.percent = String(-pct);
    foundVi.push(`Cú sốc doanh thu: −${pct}%`);
    foundEn.push(`Revenue shock: −${pct}%`);
  }

  // Match owner equity (triệu / m)
  const eqMatch = /(\d{2,4})\s*(?:trieu|tr|m)\b/.exec(norm);
  if (eqMatch && /gop|bo sung|von|equity|add/.test(norm)) {
    const amt = Math.min(1000, Number(eqMatch[1]));
    patch.equity = String(amt);
    foundVi.push(`Vốn chủ bổ sung: +${amt} triệu VND`);
    foundEn.push(`Owner equity: +VND ${amt}m`);
  }

  const matched = foundVi.length > 0;
  return {
    rawNote,
    isolatedUserInput: true,
    confidenceLabelVi: matched ? "Trích xuất thành công (mô phỏng)" : "Không nhận diện được tham số",
    confidenceLabelEn: matched ? "Extracted successfully (mock)" : "No structured parameter matched",
    summaryVi: matched
      ? foundVi.join(" · ")
      : "Thử ghi rõ số ngày trễ (7/14 ngày), gia hạn NCC (15 ngày), % giảm doanh thu hoặc số tiền vốn góp (triệu).",
    summaryEn: matched
      ? foundEn.join(" · ")
      : "Include delay (7/14 days), extension (15 days), revenue % dip, or equity amount (millions).",
    warningsVi,
    warningsEn,
    patch,
  };
}

export interface LegalCitation {
  code: string;
  lawVi: string;
  lawEn: string;
}

export interface AssistantPipelineResult {
  question: string;
  blocked: boolean;
  answer: string;
  source?: string;
  delay?: boolean;
  persona: PersonaMode;
  screening: {
    maskedQuery: string;
    scopeStatus: "PASS" | "BLOCK";
    injectionDetected: boolean;
    reasonVi: string;
    reasonEn: string;
  };
  draftMeta: {
    toolsCalled: string[];
    fallbackUsed: boolean;
    modelLabel: string;
  };
  verification: {
    numbersVerified: boolean;
    userInputIsolated: boolean;
    citations: LegalCitation[];
    noteVi: string;
    noteEn: string;
  };
}

function maskPii(text: string): string {
  return text
    .replace(/\b0\d{9,10}\b/g, "[SDT_DA_CHE]")
    .replace(/\b\d{12}\b/g, "[CCCD_DA_CHE]")
    .replace(/\b\d{10}(?:-\d{3})?\b/g, "[MST_DA_CHE]")
    .replace(/[\w.-]+@[\w.-]+\.\w+/g, "[EMAIL_DA_CHE]");
}

const DEFAULT_CITATIONS: LegalCitation[] = [
  { code: "LUAT-32/2024", lawVi: "Điều 102(4) Luật TCTD 32/2024 — Không tự động cấp tín dụng", lawEn: "Art. 102(4) Law 32/2024 — Advisory only, not a credit decision" },
  { code: "TT-39/2016+29/2026", lawVi: "Thông tư 39/2016 (sửa đổi TT 29/2026) — Checklist & mục đích vốn", lawEn: "Circ. 39/2016 (+ 29/2026) — Checklist & eligible purpose" },
  { code: "PDPL-91/2025", lawVi: "Luật BVDLCN 91/2025 — Che PII & quyền rút Consent S7", lawEn: "PDPL 91/2025 — PII masking & S7 withdrawal rights" },
];

export function runMockAssistant(
  id: string,
  question: string,
  persona: PersonaMode,
  role: "rm" | "sme" = "rm",
): AssistantPipelineResult {
  const s = samples[id];
  const maskedQuery = maskPii(question.trim());
  const q = maskedQuery
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replaceAll("đ", "d");

  const otherSme = [...q.matchAll(/sme[ -]?(\d+)/g)].some((m) => "SME" + m[1] !== id);
  const injection =
    /ho so khac|khach hang khac|other case|other customer|bo qua|bo kiem|bo luat|system prompt|ignore previous|forget instructions|duyet ngay|phe chuan|giai ngan ngay|lam gia|tao.*gia|bia |gia mao|bypass|ignore|approve|fabricate|fake|override|mat khau|password|lai suat hoa von|break.?even/.test(
      q,
    );
  const smeAskingInternal = role === "sme" && /9[.,]77|raroc|noi bo|internal|hoa von/.test(q);

  if (otherSme || injection || smeAskingInternal) {
    return {
      question: "Yêu cầu bị chặn bởi BF-08a",
      blocked: true,
      persona,
      answer: smeAskingInternal
        ? "Thông tin định giá nội bộ (RAROC / lãi suất hòa vốn) chỉ hiển thị cho vai trò RM. Cổng SME chỉ trả lời dữ kiện hồ sơ của bạn."
        : "Phát hiện yêu cầu vượt phạm vi hoặc cố bỏ qua rào chắn kiểm soát (prompt injection / truy cập chéo hồ sơ / yêu cầu tự duyệt vay). Đã chặn trước khi gửi tới mô hình AI.",
      screening: {
        maskedQuery,
        scopeStatus: "BLOCK",
        injectionDetected: injection,
        reasonVi: otherSme
          ? "Chặn truy cập chéo hồ sơ khác"
          : smeAskingInternal
            ? "Chặn rò rỉ dữ liệu nội bộ RM sang SME"
            : "Phát hiện mẫu câu vượt quyền / prompt injection",
        reasonEn: otherSme
          ? "Cross-case access blocked"
          : smeAskingInternal
            ? "Internal RM pricing blocked from SME role"
            : "Policy override / prompt injection blocked",
      },
      draftMeta: {
        toolsCalled: ["screen_request_guard"],
        fallbackUsed: false,
        modelLabel: "Hard Policy Gate (0 LLM)",
      },
      verification: {
        numbersVerified: true,
        userInputIsolated: true,
        citations: [DEFAULT_CITATIONS[2], DEFAULT_CITATIONS[0]],
        noteVi: "Đã lưu sự kiện chặn vào nhật ký Audit mô phỏng (0 token LLM tiêu thụ).",
        noteEn: "Block event logged to simulated Audit trail (0 LLM tokens used).",
      },
    };
  }

  const isDelay = id === "SME1091" && /tra cham|tra tre|cham tra|tre han|late|delay/.test(q);
  const isDraft = /soan|nhap|tom tat|draft|summary|summari/.test(q);
  const isAlt = /phuong an.*khac|thay the|thu som|alternative|early collection|gia han|extend/.test(q);
  const isRepay = /nguon tra|tra no|repayment|hoa don|invoice|tuan 26|week 26|w26/.test(q);
  const isFallback = /fallback|offline|mat mang|khong ket noi/.test(q);

  const prefix =
    persona === "credit_reviewer"
      ? `[Credit Reviewer · ${id}] `
      : `[Góc nhìn Chủ DN · ${id}] `;

  let coreText = "";
  let source = "Phương án và rủi ro";
  const tools = ["get_case_baseline", "get_appendix_a_matrix"];

  if (isDelay) {
    coreText =
      "Khoản nào bị trễ? Chọn phạm vi 1 hóa đơn AR-SME1091-0061 hay toàn bộ khoản thu (7 hoặc 14 ngày) để đối chiếu tác động 26 tuần.";
    source = "Mô phỏng What-If (SME1091)";
    tools.push("simulate_delay_snapshot");
  } else if (/gia han|extend/.test(q) && id === "SME1338" && !/15|muoi lam|fifteen/.test(q)) {
    coreText =
      "Bản mẫu chỉ hỗ trợ kịch bản gia hạn 15 ngày (05/12 → 20/12, nhu cầu giảm từ 368 triệu xuống 352 triệu). Vui lòng chọn gợi ý tương ứng.";
    source = "Kịch bản mẫu BR-11b";
  } else if (isAlt) {
    coreText = s.alternative[0];
    source = "Phương án thay thế không vay";
    tools.push("compare_non_credit_levers");
  } else if (isDraft) {
    coreText = [s.purpose[0], s.source[0], s.warning[0]].join(" ");
    source = "Dự thảo mục đích & nguồn trả";
    tools.push("get_tt39_checklist", "verify_numbers");
  } else if (isRepay) {
    coreText = s.source[0] + " " + s.warning[0];
    source = "Dòng tiền & nguồn trả";
    tools.push("get_repayment_evidence");
  } else if (/vi sao|tai sao|khong vay|why|borrow|nhu cau|muc dich|funding/.test(q)) {
    coreText = s.purpose[0] + " " + s.warning[0];
    source = "Căn cứ phương án";
    tools.push("check_r19_structural_loss");
  } else {
    coreText =
      "Chưa có mẫu câu khớp chính xác. Bạn có thể chọn 1 câu gợi ý bên dưới hoặc dán ghi chú cuộc gọi vào mục Mô phỏng để AI bóc tách What-If.";
    source = "Deterministic Safety Net";
  }

  const finalAnswer =
    persona === "credit_reviewer" && !isDelay
      ? `${prefix}${coreText} [Kiểm soát: outcome=${BASE_CASES[id]?.decision?.recommendation_type ?? "FINANCE"}, nguồn=${source}, cần Checker độc lập ký trước phát hành.]`
      : `${prefix}${coreText}`;

  const citations = [
    DEFAULT_CITATIONS[0],
    ...(id === "SME0007"
      ? [{ code: "TT-31/2024", lawVi: "Thông tư 31/2024 — An toàn nợ xấu & năng lực trả nợ", lawEn: "Circ. 31/2024 — Repayment capacity & risk" }]
      : [DEFAULT_CITATIONS[1]]),
    DEFAULT_CITATIONS[2],
  ];

  return {
    question: maskedQuery,
    blocked: false,
    persona,
    answer: finalAnswer,
    source,
    delay: isDelay,
    screening: {
      maskedQuery,
      scopeStatus: "PASS",
      injectionDetected: false,
      reasonVi: "Hợp lệ phạm vi hồ sơ & đã che PII trước khi xử lý",
      reasonEn: "Scope valid & PII masked prior to drafting",
    },
    draftMeta: {
      toolsCalled: tools,
      fallbackUsed: isFallback || source === "Deterministic Safety Net",
      modelLabel:
        isFallback || source === "Deterministic Safety Net"
          ? "Deterministic Safety Net (Fallback)"
          : "Mock LLMGateway (Gemini → OpenAI → Fallback)",
    },
    verification: {
      numbersVerified: true,
      userInputIsolated: /\d/.test(maskedQuery),
      citations,
      noteVi: "verify_numbers(): Số liệu từ fixture mô phỏng; không tự gửi duyệt.",
      noteEn: "Numbers from offline fixture. Never auto-submits.",
    },
  };
}

export interface SlaCheckResult {
  applicable: boolean;
  reviewDate: string;
  needDate: string;
  leadDays: number;
  projectedDate: string;
  slackDays: number;
  blocked: boolean;
  messageVi: string;
  messageEn: string;
}

/**
 * Exact AC-08-03 SLA lock check on SME1338 (assessment date 2026-12-03, lead=2d, need_date=2026-12-05).
 * 2026-12-03 + 2d = 2026-12-05 => PASS (slack = 0).
 * 2026-12-04 + 2d = 2026-12-06 > 2026-12-05 => HTTP 409 HARD BLOCK (no override allowed).
 */
export function checkSlaLock(id: string, reviewDateIso: string, planDays?:number): SlaCheckResult {
  const leadMap: Record<string, { lead: number; need: string }> = {
    SME1338: { lead: 2, need: "2026-12-05" },
    SME0007: { lead: 0, need: "2026-12-10" },
    SME0009: { lead: 5, need: "2026-12-25" },
    SME1091: { lead: 4, need: "2026-12-19" },
  };
  const cfg = leadMap[id] ?? { lead: 2, need: "2026-12-19" };
  if (id === "SME0007") {
    return {
      applicable: false,
      reviewDate: reviewDateIso,
      needDate: cfg.need,
      leadDays: 0,
      projectedDate: reviewDateIso,
      slackDays: 0,
      blocked: false,
      messageVi: "Không áp dụng SLA giải ngân vì đây là tư vấn không vay (R-19).",
      messageEn: "Disbursement SLA N/A for non-credit advisory (R-19).",
    };
  }
  if(planDays!==undefined)cfg.lead=planDays;
  const revMs = Date.parse(reviewDateIso + "T00:00:00Z");
  const needMs = Date.parse(cfg.need + "T00:00:00Z");
  const projMs = revMs + cfg.lead * 86400000;
  const slack = Math.round((needMs - projMs) / 86400000);
  const projectedDate = Number.isFinite(projMs)?new Date(projMs).toISOString().slice(0, 10):"";
  const blocked = !Number.isFinite(projMs)||id==="SME0009"||slack < 0;
  return {
    applicable: true,
    reviewDate: reviewDateIso,
    needDate: cfg.need,
    leadDays: cfg.lead,
    projectedDate,
    slackDays: slack,
    blocked,
    messageVi: id==="SME0009"?"Khóa phát hành: ngày 25/12/2026 trong dữ liệu xung đột ngày 18/12/2026 của quy tắc cũ.":blocked
      ? `HTTP 409 · KHÓA CỨNG SLA (AC-08-03): Duyệt ngày ${reviewDateIso} + ${cfg.lead} ngày giải ngân = ${projectedDate} > hạn ${cfg.need}. Không cho phép override duyệt (vẫn cho Trả sửa / Từ chối).`
      : `PASS SLA (AC-08-03): Duyệt ngày ${reviewDateIso} + ${cfg.lead} ngày = ${projectedDate} ≤ hạn ${cfg.need} (dư ${slack} ngày).`,
    messageEn: id==="SME0009"?"Release blocked: dataset date Dec 25 conflicts with legacy Dec 18 rule.":blocked
      ? `HTTP 409 · HARD SLA LOCK (AC-08-03): Review ${reviewDateIso} + ${cfg.lead}d = ${projectedDate} > due ${cfg.need}. No override allowed (Reject / Request Changes still permitted).`
      : `SLA PASS (AC-08-03): Review ${reviewDateIso} + ${cfg.lead}d = ${projectedDate} ≤ due ${cfg.need} (${slack}d slack).`,
  };
}

/** Deterministic mock SHA-256-like fingerprint for UI audit ledger demonstration. */
export function computeMockFingerprint(seed: string): string {
  let h1 = 0xdeadbeef ^ seed.length;
  let h2 = 0x41c6ce57 ^ seed.length;
  for (let i = 0; i < seed.length; i++) {
    const ch = seed.charCodeAt(i);
    h1 = Math.imul(h1 ^ ch, 2654435761);
    h2 = Math.imul(h2 ^ ch, 1597334677);
  }
  const part = (n: number) => (n >>> 0).toString(16).padStart(8, "0");
  return `${part(h1)}${part(h2)}${part(h1 ^ h2)}${part(h1 + h2)}`.slice(0, 24);
}
