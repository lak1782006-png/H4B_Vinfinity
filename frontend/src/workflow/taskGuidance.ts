export type TaskGuidance = {
  taskVi: string;
  taskEn: string;
  whyVi: string;
  whyEn: string;
  evidenceVi: string;
  evidenceEn: string;
  actionVi: string;
  actionEn: string;
  validChoicesVi: string;
  validChoicesEn: string;
  outcomeVi: string;
  outcomeEn: string;
  missingHintVi: string;
  missingHintEn: string;
};

/**
 * 7-part verification guidance matching V3.1 Plan Section 10 & AC09.
 * Pure instructional copy — never alters Rules Engine, SLA, or WorkflowPort contracts.
 */
export const TASK_GUIDANCE: Record<string, TaskGuidance> = {
  SME1091: {
    taskVi: "Xác minh ngày dự kiến thu tiền từ hóa đơn AR-SME1091-0061 (5.519 triệu đồng).",
    taskEn: "Verify the expected buyer payment date for invoice AR-SME1091-0061 (VND 5,519m).",
    whyVi: "Phương án bao thanh toán dựa vào khoản thu này. Nếu ngày thu thay đổi, cần đánh giá lại khả năng hoàn trả.",
    whyEn: "This receivable directly repays the factoring facility; date shifts invalidate repayment coverage.",
    evidenceVi: "AR-SME1091-0061, hóa đơn bán hàng, ĐKDN, tờ khai thuế 12 tháng và danh sách phải thu.",
    evidenceEn: "AR-SME1091-0061, sales invoice, business registration, 12m tax returns and AR list.",
    actionVi: "Đối chiếu ngày bên mua xác nhận với ngày dự kiến 11/02/2027. Chỉ xác nhận khi trùng khớp và có mã tham chiếu từ 5 ký tự.",
    actionEn: "Enter 2027-02-11, at least a 5-character confirmation ref, and complete all checklist items.",
    validChoicesVi: "Bao thanh toán P-VPB-FACT (100%) hoặc Hạn mức P-VPB-LIMIT (3,33%, chỉ tư vấn có điều kiện). Đổi gói phải ghi lý do và xác minh lại.",
    validChoicesEn: "Factoring P-VPB-FACT (100%) or Limit P-VPB-LIMIT (3.33%, conditional only). Changing plan requires reason and re-verification.",
    outcomeVi: "FACT có thể gửi Checker và cho phép SME gửi nhu cầu sau duyệt. LIMIT luôn khóa gửi nhu cầu trong bản mẫu. [Phân tầng BRD v3.0: ENHANCED · 4 mắt — CIC 2 + thiếu chứng từ]",
    outcomeEn: "FACT can proceed to Checker and loan request after approval. LIMIT always blocks loan requests. [BRD v3.0 tier: ENHANCED · 4-Eyes — CIC 2 + missing docs]",
    missingHintVi: "Cần xác nhận đúng ngày 11/02/2027, mã tham chiếu ≥ 5 ký tự và tích đủ mục còn thiếu.",
    missingHintEn: "Requires date 2027-02-11, reference >= 5 chars, and completed checklist.",
  },
  SME0009: {
    taskVi: "Xác nhận hạn chi 25/12/2026 (AP-SME0009-0037) và đối chiếu chứng từ nguồn trả.",
    taskEn: "Confirm the 25 Dec 2026 due date (AP-SME0009-0037) and verify repayment evidence.",
    whyVi: "Hồ sơ thị trường cần vốn mùa vụ 5,306 tỷ đồng; giải ngân MB WC 10 ngày hoặc VPBank REV 8 ngày đều kịp hạn 25/12/2026.",
    whyEn: "Seasonal market case needs VND 5.306bn; both MB WC (10d) and VPBank REV (8d) meet the 25 Dec 2026 deadline.",
    evidenceVi: "AP-SME0009-0037, lịch thanh toán nhà cung cấp và chứng từ nguồn trả cụ thể.",
    evidenceEn: "AP-SME0009-0037, supplier schedule and specific repayment evidence.",
    actionVi: "So sánh MB WC (10 ngày, chi phí thấp hơn) và VPBank REV (8 ngày), kiểm tra hồ sơ rồi trình Kiểm soát viên duyệt.",
    actionEn: "Compare MB WC (10d, lower cost) vs VPBank REV (8d), check documents, then submit for Reviewer approval.",
    validChoicesVi: "MB WC (P-MB-WC, 100%) hoặc VPBank REV (P-VPB-REV, 100%). Đổi phương án phải ghi rõ lý do.",
    validChoicesEn: "MB WC (P-MB-WC, 100%) or VPBank REV (P-VPB-REV, 100%). Changing plan requires a written reason.",
    outcomeVi: "Sau khi Checker duyệt (Approve / Request changes / Reject), hồ sơ hoàn tất quy trình 4 mắt. [Phân tầng BRD v3.0: ENHANCED · 4 mắt — Market scope + > 5 tỷ]",
    outcomeEn: "After Checker decision (Approve / Request changes / Reject), the 4-eyes review completes. [BRD v3.0 tier: ENHANCED · 4-Eyes — Market scope + > VND 5bn]",
    missingHintVi: "Cần tích đủ mục kiểm tra chứng từ và xác nhận nguồn trả trước khi gửi Checker.",
    missingHintEn: "Complete document checks and confirm repayment evidence before submitting to Checker.",
  },
  SME0007: {
    taskVi: "Rà soát cơ cấu chi phí, biên lợi nhuận gộp và công nợ quá hạn (192,864 triệu).",
    taskEn: "Review cost structure, gross margin and overdue receivables (VND 192.864m).",
    whyVi: "Lãi gộp 15,24% thấp hơn chi phí vận hành 25,14%. Vay thêm khiến số dư tuần 26 âm sâu hơn (−3.249.727.940 đ).",
    whyEn: "Gross margin (15.24%) trails OpEx (25.14%); borrowing worsens week 26 balance (−VND 3,249,727,940).",
    evidenceVi: "Cơ cấu thu chi, công nợ quá hạn 192,864 triệu đồng và mô phỏng sau vay.",
    evidenceEn: "Revenue/cost breakdown, VND 192.864m overdue AR, and post-loan comparison.",
    actionVi: "Hoàn tất các mục rà soát kế hoạch không vay, đối chiếu nội dung AI và gửi Checker duyệt nội dung phi tín dụng.",
    actionEn: "Complete non-credit review items, verify AI copy, and submit to Checker for advisory release.",
    validChoicesVi: "Chỉ tư vấn không vay. Không có đề xuất vay hay thẩm định tín dụng.",
    validChoicesEn: "Non-credit plan only. No loan options or credit appraisal.",
    outcomeVi: "Có thể phát hành tư vấn không vay sau khi Checker duyệt; chặn mọi yêu cầu vay. [Phân tầng BRD v3.0: ENHANCED · 4 mắt — R-19 lỗ cấu trúc]",
    outcomeEn: "Releasable as non-credit advice after Checker approval; loan requests stay blocked. [BRD v3.0 tier: ENHANCED · 4-Eyes — R-19 structural loss]",
    missingHintVi: "Cần đánh dấu đủ các đầu việc theo dõi thu nợ và rà chi phí trước khi gửi Checker.",
    missingHintEn: "Complete all overdue-collection and cost-review checklist items before submitting.",
  },
  SME1338: {
    taskVi: "Ngày 05/12/2026 là hạn trả tiền hàng. Đối chiếu riêng nguồn trả nợ với 372.730.564 đ gốc và lãi dự kiến.",
    taskEn: "The supplier bill is due on 5 Dec 2026. Verify the repayment source separately against VND 372,730,564 in principal and interest.",
    whyVi: "Từ 03/12 chỉ còn 2 ngày. Ngay cả khi thu đủ 51.986.000 đ từ AR-SME1338-0054, nguồn trả vẫn thiếu 320.744.564 đ. Khoản thu chưa được xác nhận.",
    whyEn: "From 03 Dec only 2 calendar days remain; unconfirmed AR-SME1338-0054 (VND 51.986m) leaves VND 320,744,564 uncovered.",
    evidenceVi: "AP-SME1338-0037 (383,94 triệu), AR-SME1338-0054, giấy ĐK HKD và ủy quyền CIC.",
    evidenceEn: "AP-SME1338-0037 (VND 383.94m), AR-SME1338-0054, business registration and CIC auth.",
    actionVi: "Nhập căn cứ/bằng chứng nguồn trả, bấm Gửi đánh giá lại, tích đủ 3/3 chứng từ rồi trình Checker xem xét (gia hạn 15 ngày chỉ là kịch bản mô phỏng).",
    actionEn: "Record repayment evidence, click Request reassessment, complete 3/3 docs, then submit to Checker (a 15-day extension is scenario-only).",
    validChoicesVi: "Ứng viên OD (368 triệu, 20,4%) ở chế độ có điều kiện. Cho phép trình Checker để xem xét trả sửa hoặc từ chối.",
    validChoicesEn: "Candidate OD (VND 368m, 20.4%) in conditional mode. Can be submitted to Checker for Request changes or Reject.",
    outcomeVi: "Checker có thể Yêu cầu chỉnh sửa hoặc Từ chối; nút Duyệt và phát hành vẫn khóa cứng cho đến khi nguồn trả 320.744.564 đ được xác minh.",
    outcomeEn: "Checker may Request changes or Reject; Approve and release stays hard-locked until the VND 320,744,564 repayment gap is verified.",
    missingHintVi: "Cần nhập căn cứ và bấm Gửi đánh giá lại, tích đủ 3/3 chứng từ trước khi trình Checker (khoảng hở 320,745 triệu vẫn khóa duyệt phát hành).",
    missingHintEn: "Enter evidence, click Request reassessment, and complete 3/3 docs to submit to Checker (VND 320.745m gap still locks final approval).",
  },
};
