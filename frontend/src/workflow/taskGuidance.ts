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
    outcomeVi: "FACT có thể gửi Checker và cho phép SME gửi nhu cầu sau duyệt. LIMIT luôn khóa gửi nhu cầu trong bản mẫu.",
    outcomeEn: "FACT can proceed to Checker and loan request after approval. LIMIT always blocks loan requests.",
    missingHintVi: "Cần xác nhận đúng ngày 11/02/2027, mã tham chiếu ≥ 5 ký tự và tích đủ mục còn thiếu.",
    missingHintEn: "Requires date 2027-02-11, reference >= 5 chars, and completed checklist.",
  },
  SME0009: {
    taskVi: "Đối chiếu xung đột ngày cần vốn 25/12/2026 (dữ liệu) và 18/12/2026 (quy tắc cũ).",
    taskEn: "Reconcile conflicting capital-need dates: 25 Dec 2026 (data) vs 18 Dec 2026 (legacy rule).",
    whyVi: "Cần xác định chính xác hạn chi và nguồn hoàn trả để tính khả năng giải ngân kịp hạn. Số dư phục hồi tuần 21 chưa tự chứng minh nguồn trả.",
    whyEn: "Accurate due date and repayment source are required to confirm SLA feasibility. Week 21 recovery alone is insufficient.",
    evidenceVi: "AP-SME0009-0037, lịch thanh toán nhà cung cấp và chứng từ nguồn trả cụ thể.",
    evidenceEn: "AP-SME0009-0037, supplier schedule and specific repayment evidence.",
    actionVi: "Xem so sánh hai phương án (MB WC 10 ngày / VPB REV 8 ngày), ghi nhận căn cứ nếu cần và dừng chờ nguồn dữ liệu thống nhất.",
    actionEn: "Review options (MB WC 10d / VPB REV 8d), record notes if needed, and wait for aligned source data.",
    validChoicesVi: "Chỉ xem so sánh và chờ xác nhận. Không có nút bỏ qua khóa hay sửa ngày nguồn từ giao diện.",
    validChoicesEn: "Read-only comparison while held. No UI bypass or source date override allowed.",
    outcomeVi: "Giữ ngày 25/12/2026 theo dữ liệu. Chưa thể gửi Checker hoặc phát hành.",
    outcomeEn: "Stays locked; displays dataset date 25 Dec 2026; cannot enter Checker queue.",
    missingHintVi: "Bị khóa bởi xung đột ngày giữa dữ liệu và quy tắc cũ — ghi chú hay đổi gói không gỡ được khóa.",
    missingHintEn: "Locked by date conflict — notes or switching products cannot clear this block.",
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
    outcomeVi: "Có thể phát hành tư vấn không vay sau khi Checker duyệt; chặn mọi yêu cầu vay.",
    outcomeEn: "Releasable as non-credit advice after Checker approval; loan requests stay blocked.",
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
    actionVi: "Mở đối chiếu nguồn trả; ghi nhận căn cứ nếu có. Gia hạn 15 ngày chỉ là kịch bản mô phỏng, không phải quyền gỡ khóa.",
    actionEn: "Inspect uncovered repayment; record evidence locally. A 15-day extension is only a scenario, never an unlock.",
    validChoicesVi: "Chỉ xem ứng viên OD (368 triệu, 20,4%) và chờ chứng cứ bổ sung. Không cho tự xác nhận đủ nguồn trả.",
    validChoicesEn: "Candidate OD (VND 368m, 20.4%) read-only while awaiting evidence. Self-certification disabled.",
    outcomeVi: "Tiếp tục khóa gửi Checker và phát hành tư vấn vay kể cả khi RM có ghi chú.",
    outcomeEn: "Remains locked from Checker submission and release even with RM notes.",
    missingHintVi: "Chưa đủ căn cứ về nguồn trả (chênh 320,745 triệu) và chứng từ HKD/CIC bắt buộc (lưu ý: hồi phục tuần 4, r19b_flag=False).",
    missingHintEn: "Blocked by VND 320,744,564 unverified repayment gap and missing HKD/CIC paperwork (note: recovers W4, r19b_flag=False).",
  },
};
