type Text = [string, string];
type Sample = {
  scope: "market" | "vpbank";
  repaymentBlocked?: boolean;
  need: number;
  loan: number;
  due: string;
  title: Text;
  purpose: Text;
  source: Text;
  warning: Text;
  alternative: Text;
  items: [Text, string, string, boolean][];
};
export const samples: Record<string, Sample> = {
  SME0009: {
    scope: "market",
    repaymentBlocked: false,
    need: 5306000000,
    loan: 5306000000,
    due: "25/12/2026",
    title: ["Nhập hàng trước mùa bán", "Seasonal inventory"],
    purpose: [
      "Thanh toán lô hàng AP-SME0009-0037. Phương án MB dự kiến dùng vốn trong 124 ngày.",
      "Pay supplier bill AP-SME0009-0037. The MB option assumes 124 days of funding.",
    ],
    source: [
      "Dòng tiền dự kiến phục hồi vào tuần 21, ngày 28/04/2027.",
      "Cash is forecast to recover in week 21, on 28 Apr 2027.",
    ],
    warning: [
      "Chưa xác định được bên trả, hóa đơn và ngày nhận tiền cụ thể. Không dùng tổng thu tuần 21 làm bằng chứng.",
      "Identify the payer, invoice and payment date. Week 21 total inflows are insufficient evidence.",
    ],
    alternative: [
      "MB cần 10 ngày, chi phí khoảng 229,196 triệu đồng. VPBank cần 8 ngày và khoảng 262,160 triệu đồng. Có thể thương lượng lùi hạn trả nhà cung cấp.",
      "MB takes 10 days at about VND 229.196m. VPBank takes 8 days at about VND 262.160m. Consider negotiating a supplier extension.",
    ],
    items: [
      [["Hóa đơn nhập hàng", "Supplier invoice"], "RM", "04/12", true],
      [
        ["Xác nhận lịch thu tiền", "Collection schedule confirmation"],
        "SME",
        "08/12",
        false,
      ],
      [["Chứng từ nguồn trả", "Repayment evidence"], "RM", "10/12", false],
    ],
  },
  SME1091: {
    scope: "vpbank",
    need: 4035000000,
    loan: 4035000000,
    due: "19/12/2026",
    title: ["Khách hàng trả chậm", "Late customer payments"],
    purpose: [
      "Bù khoản thiếu từ tuần 3 bằng bao thanh toán trong 54 ngày. Chi phí dự kiến 97,923 triệu đồng.",
      "Cover the gap from week 3 with 54 days of factoring. Estimated cost is VND 97.923m.",
    ],
    source: [
      "Hóa đơn AR-SME1091-0061 trị giá 5,519 tỷ đồng, dự kiến thu ngày 11/02/2027.",
      "Invoice AR-SME1091-0061 for VND 5.519bn is due on 11 Feb 2027.",
    ],
    warning: [
      "Cần xác nhận ngày trả với bên mua. Không dùng cùng hóa đơn để vừa thu sớm vừa bao thanh toán.",
      "Confirm timing with the buyer. Never count early collection and factoring on the same invoice together.",
    ],
    alternative: [
      "Nếu bên mua đồng ý trả kịp hạn, chiết khấu 1,5% tương đương 82,785 triệu đồng, thấp hơn chi phí bao thanh toán khoảng 15,138 triệu đồng.",
      "If the buyer can pay in time, a 1.5% discount costs VND 82.785m, about VND 15.138m less than factoring.",
    ],
    items: [
      [["Hóa đơn bán hàng", "Sales invoice"], "RM", "04/12", true],
      [
        ["Giấy đăng ký doanh nghiệp", "Business registration"],
        "SME",
        "07/12",
        false,
      ],
      [
        ["Tờ khai thuế 12 tháng", "12 months of tax returns"],
        "SME",
        "09/12",
        false,
      ],
      [["Xác nhận công nợ", "Receivables confirmation"], "RM", "10/12", false],
    ],
  },
  SME0007: {
    scope: "market",
    need: 3349000000,
    loan: 0,
    due: "10/12/2026",
    title: ["Ưu tiên xử lý lỗ vận hành", "Address operating losses first"],
    purpose: [
      "Biên gộp 15,24% thấp hơn tỷ lệ chi phí vận hành 25,14%. Không đề xuất vay để bù lỗ kéo dài.",
      "Gross margin of 15.24% is below the 25.14% operating expense ratio. Avoid borrowing to cover recurring losses.",
    ],
    source: [
      "Tuần 26 dự kiến âm 3,077 tỷ đồng khi không vay và âm 3,250 tỷ đồng sau vay và hoàn trả.",
      "Week 26 ends at about −VND 3.077bn without borrowing versus −VND 3.250bn after repayment.",
    ],
    warning: [
      "Tài sản bảo đảm không tạo ra dòng tiền trả nợ. Khoản vay giả định làm tăng chi phí khoảng 173,203 triệu đồng.",
      "Collateral does not generate repayment cash. The simulated loan adds VND 173.203m in costs.",
    ],
    alternative: [
      "Đôn đốc thu hồi 192,864 triệu đồng quá hạn, rà soát giá vận tải và chi phí trước khi xem xét vốn chủ.",
      "Follow up VND 192.864m overdue and review freight pricing and operating costs before assessing an equity injection.",
    ],
    items: [
      [
        ["Đối chiếu công nợ quá hạn", "Reconcile overdue receivables"],
        "SME",
        "04/12",
        false,
      ],
      [
        ["Rà soát đơn giá và chi phí", "Review prices and costs"],
        "SME",
        "08/12",
        false,
      ],
      [["Đánh giá lại dòng tiền", "Reassess cash flow"], "RM", "10/12", false],
    ],
  },
  SME1338: {
    scope: "vpbank",
    repaymentBlocked: false,
    need: 368000000,
    loan: 368000000,
    due: "05/12/2026",
    title: ["Hóa đơn đến hạn thứ Bảy", "Supplier payment due Saturday"],
    purpose: [
      "Thanh toán hóa đơn AP-SME1338-0037 trị giá 383,94 triệu đồng. Còn hai ngày lịch để xử lý.",
      "Pay bill AP-SME1338-0037 of VND 383.94m. Only two calendar days remain.",
    ],
    source: [
      "Khoản phải thu AR-SME1338-0054 dự kiến ngày 28/12/2026 là 51,986 triệu đồng, chưa xác nhận.",
      "Unconfirmed invoice AR-SME1338-0054 is expected to bring in VND 51.986m on 28 Dec 2026.",
    ],
    warning: [
      "Nghĩa vụ dự kiến 372,731 triệu đồng. Ngay cả khi thu đủ hóa đơn, vẫn phải xác minh nguồn cho 320,745 triệu đồng còn lại.",
      "Expected repayment is VND 372.731m. Even if collected in full, another VND 320.745m needs a verified source.",
    ],
    alternative: [
      "Nếu nhà cung cấp đồng ý gia hạn 15 ngày đến 20/12/2026, nhu cầu còn 352 triệu đồng. Kiểm tra ngày xử lý thực tế.",
      "A 15-day supplier extension to 20 Dec 2026 leaves a VND 352m need. Verify actual processing dates.",
    ],
    items: [
      [["Hóa đơn nhà cung cấp", "Supplier invoice"], "RM", "03/12", true],
      [
        [
          "Giấy chứng nhận đăng ký hộ kinh doanh",
          "Household business registration",
        ],
        "SME",
        "04/12",
        false,
      ],
      [
        ["Giấy ủy quyền tra cứu CIC", "CIC authorization"],
        "SME",
        "04/12",
        false,
      ],
    ],
  },
};
