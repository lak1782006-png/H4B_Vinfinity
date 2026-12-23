import { build } from "esbuild";
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..");
const outJson = path.join(root, "src/features/demo/verifiedAdvice.json");
const checkOnly = process.argv.includes("--check");

const driver = `
import rawCases from ${JSON.stringify(path.join(root, "scripts/cases.json").replaceAll("\\", "/"))};
import { portfolioCase, maker, checker } from ${JSON.stringify(path.join(root, "src/workflow/portfolio.ts").replaceAll("\\", "/"))};
import { mayRelease, mayRequest } from ${JSON.stringify(path.join(root, "src/workflow/contract.ts").replaceAll("\\", "/"))};
import { samples } from ${JSON.stringify(path.join(root, "src/features/advice/samples.ts").replaceAll("\\", "/"))};
import { computeMockFingerprint } from ${JSON.stringify(path.join(root, "src/features/demo/mockAdapter.ts").replaceAll("\\", "/"))};

function fp(id) {
  const c = rawCases[id];
  return computeMockFingerprint(JSON.stringify([
    c.sme_id,
    c.gap_metrics,
    c.case_summary.pham_vi_tu_van,
    c.decision?.recommendation_type,
    c.decision?.primary_product?.product_id ?? null,
    c.cashflow_26w.map(w => [w.tuan, w.thu_ky_vong_vnd, w.chi_ky_vong_vnd, w.so_du_cuoi_vnd])
  ]));
}

export async function generateAll() {
  const result = {};

  // SME1091: valid verify -> submit -> checker approve (P-VPB-FACT)
  {
    const file = portfolioCase("SME1091", () => {});
    file.grant();
    const rm = file.port(maker);
    let s = await rm.read();
    s = await rm.send(s.version, {
      type: "RECHECK",
      evidence: "AR-SME1091-0061|2027-02-11|Xác nhận bên mua dữ liệu mẫu"
    });
    file.record("Xác nhận mẫu cho tư vấn SME độc lập.", 0);
    s = await rm.send(s.version, { type: "SUBMIT", verified: true });
    const ck = file.port(checker);
    let sc = await ck.read();
    sc = await ck.send(sc.version, {
      type: "APPROVE",
      comment: "Đã đối chiếu xác nhận ngày thu mẫu AR-SME1091-0061.",
      reviewDate: "2026-12-03"
    });
    if (!sc.visible || !mayRelease(sc.advice) || !mayRequest(sc)) {
      throw new Error("SME1091 failed real release/request guards");
    }
    const adv = sc.advice;
    const sum = adv.summary;
    const need = samples.SME1091.need;
    const coveragePct = sc.staff.coveragePct[adv.planId];
    result.SME1091 = {
      status: "APPROVED",
      caseId: "SME1091",
      planId: adv.planId,
      traceId: adv.traceId,
      dataFingerprint: fp("SME1091"),
      reviewVersion: sc.reviewVersion,
      approvedVersion: sc.version,
      reviewDate: "2026-12-03",
      release: adv.permission.release,
      requestLoan: adv.permission.requestLoan,
      shortageVnd: adv.permission.shortageVnd,
      makerId: sc.staff.maker,
      checkerId: checker.id,
      fields: {
        optionLabelVi: sum.label,
        optionLabelEn: "VPBank domestic factoring",
        reasonVi: "Khoản phải thu AR-SME1091-0061 đã có xác nhận ngày thu mẫu, giúp bù đủ nhu cầu gốc.",
        reasonEn: "Invoice AR-SME1091-0061 has sample buyer confirmation, covering the full baseline need.",
        needVnd: need,
        coverageVnd: sum.limitVnd,
        coveragePct,
        shortageVnd: 0,
        ratePct: sum.ratePct,
        disbursementDays: sum.days,
        costVnd: sum.costVnd,
        usageDays: sum.usageDays,
        repaymentSourceVi: samples.SME1091.source[0],
        repaymentSourceEn: samples.SME1091.source[1],
        riskVi: samples.SME1091.warning[0],
        riskEn: samples.SME1091.warning[1],
        conditionsVi: "Chỉ áp dụng cho dự báo gốc. Không kết hợp chiết khấu thu sớm và bao thanh toán trên cùng một hóa đơn.",
        conditionsEn: "Based on baseline forecast. Do not combine early collection discount and factoring on the same invoice.",
        aiExplanationVi: "Khoản thu dự kiến bù đủ nhu cầu nếu bên mua thanh toán đúng ngày 11/02/2027. Chi phí ước tính 97.923.370 đ trong 54 ngày.",
        aiExplanationEn: "Expected collection covers the full need if paid on 11 Feb 2027. Estimated cost is VND 97,923,370 over 54 days.",
        nextActionVi: "Có thể gửi nhu cầu vay mô phỏng qua hộp thoại xác nhận riêng hoặc chỉ xem tham khảo.",
        nextActionEn: "You may send a simulated financing request via separate confirmation, or keep for reference."
      }
    };
  }

  // SME0007: valid noncredit advisory verify -> submit -> checker approve
  {
    const file = portfolioCase("SME0007", () => {});
    file.grant();
    const rm = file.port(maker);
    let s = await rm.read();
    file.record("Đối chiếu công nợ quá hạn và biên lợi nhuận mẫu.", 0);
    s = await rm.send(s.version, { type: "SUBMIT", verified: true });
    const ck = file.port(checker);
    let sc = await ck.read();
    sc = await ck.send(sc.version, {
      type: "APPROVE",
      comment: "Đồng ý khuyến nghị không vay (R-19).",
      reviewDate: "2026-12-03"
    });
    if (!sc.visible || !mayRelease(sc.advice) || mayRequest(sc)) {
      throw new Error("SME0007 failed noncredit release/request guards");
    }
    const adv = sc.advice;
    result.SME0007 = {
      status: "APPROVED",
      caseId: "SME0007",
      planId: null,
      traceId: adv.traceId,
      dataFingerprint: fp("SME0007"),
      reviewVersion: sc.reviewVersion,
      approvedVersion: sc.version,
      reviewDate: "2026-12-03",
      release: adv.permission.release,
      requestLoan: false,
      shortageVnd: null,
      makerId: sc.staff.maker,
      checkerId: checker.id,
      fields: {
        optionLabelVi: "Không đề xuất vay · Ưu tiên thu nợ & giảm chi phí",
        optionLabelEn: "Do not borrow · Collect receivables & cut costs",
        reasonVi: samples.SME0007.purpose[0],
        reasonEn: samples.SME0007.purpose[1],
        needVnd: samples.SME0007.need,
        coverageVnd: null,
        coveragePct: null,
        shortageVnd: null,
        ratePct: null,
        disbursementDays: null,
        costVnd: null,
        usageDays: null,
        repaymentSourceVi: samples.SME0007.source[0],
        repaymentSourceEn: samples.SME0007.source[1],
        riskVi: samples.SME0007.warning[0],
        riskEn: samples.SME0007.warning[1],
        conditionsVi: "Không áp dụng vay vốn. Rà soát giá cước, chi phí vận hành và đôn đốc 192.864.000 đ công nợ quá hạn trước khi đánh giá lại.",
        conditionsEn: "Borrowing not applicable. Review freight pricing, operating costs and collect VND 192,864,000 overdue before reassessing.",
        aiExplanationVi: "Ưu tiên thu nợ quá hạn và rà lại giá cước trước khi đánh giá lại. Vay thêm khiến số dư tuần 26 âm sâu hơn (−3.249.727.940 đ).",
        aiExplanationEn: "Prioritize overdue collections and pricing review before reassessing. Borrowing worsens week 26 closing balance (−VND 3,249,727,940).",
        nextActionVi: "Thực hiện kế hoạch cải thiện dòng tiền: thu nợ quá hạn và rà chi phí. Không gửi đề nghị vay.",
        nextActionEn: "Follow the cash-flow recovery plan: collect overdue invoices and cut costs. No loan request."
      }
    };
  }

  // SME0009: seasonal working capital due Fri 25/12/2026 (canonical P-MB-WC, no RM-only 9.77% leak)
  {
    const file = portfolioCase("SME0009", () => {});
    file.grant();
    const rm = file.port(maker);
    const s0 = await rm.read();
    await rm.act({ type: "NOTE", text: "Verified AP-SME0009-0037 due 2026-12-25 and repayment docs." });
    await rm.act({ type: "SUBMIT" });
    const chk = file.port(checker);
    const s1 = await chk.read();
    await chk.act({ type: "APPROVE", version: s1.version, comment: "Approved 25/12/2026 seasonal option." });
    const finalS = await chk.read();
    if (!mayRelease(finalS.advice) || !s0.staff.preferred) {
      throw new Error("SME0009 must release cleanly for 25/12/2026");
    }
    result.SME0009 = {
      status: "APPROVED",
      caseId: "SME0009",
      planId: "P-MB-WC",
      traceId: "SME0009/P-MB-WC",
      dataFingerprint: fp("SME0009"),
      reviewVersion: finalS.version,
      approvedVersion: finalS.version + 1,
      reviewDate: "2026-12-03",
      release: "eligible",
      requestLoan: true,
      shortageVnd: 0,
      makerId: maker.id,
      checkerId: checker.id,
      fields: {
        optionLabelVi: "Vốn lưu động mùa vụ (MB WC) · Đề xuất chính",
        optionLabelEn: "Seasonal working capital (MB WC) · Primary option",
        reasonVi: "Hạn thanh toán nhà cung cấp AP-SME0009-0037 rơi vào thứ Sáu 25/12/2026. Phương án MB WC giải ngân dự kiến 10 ngày, đáp ứng 100% nhu cầu vốn mùa vụ 5,306 tỷ đồng.",
        reasonEn: "Supplier bill AP-SME0009-0037 is due Friday 25 Dec 2026. MB WC disburses in ~10 days and covers 100% of the VND 5.306bn seasonal need on time.",
        needVnd: 5306000000,
        coverageVnd: 5306000000,
        coveragePct: 100,
        shortageVnd: 0,
        ratePct: 10.36,
        disbursementDays: 10,
        costVnd: 229195941,
        usageDays: 124,
        repaymentSourceVi: "Dòng tiền bán hàng sau nhập hàng mùa vụ; số dư phục hồi mạnh từ tuần 21.",
        repaymentSourceEn: "Sales cash inflows after seasonal restocking; balance recovers strongly from week 21.",
        riskVi: "Cần xác nhận tiến độ tiêu thụ hàng tồn kho và lịch trả tiền hàng cụ thể trước khi ký hợp đồng vay.",
        riskEn: "Confirm inventory sell-through pace and supplier payment timing before finalizing any loan agreement.",
        conditionsVi: "Bổ sung tờ khai thuế và sao kê ngân hàng theo yêu cầu hồ sơ vay.",
        conditionsEn: "Provide tax filings and bank statements required for credit intake.",
        aiExplanationVi: "Bạn cần 5,306 tỷ đồng trước ngày 25/12/2026 để nhập hàng mùa cao điểm. Phương án vay vốn lưu động 10 ngày giúp bù đủ thiếu hụt với chi phí dự kiến 229,196 triệu đồng trong 124 ngày (chỉ là tư vấn tham khảo, không phải cam kết duyệt vay).",
        aiExplanationEn: "You need VND 5.306bn before 25 Dec 2026 for peak-season inventory. This 10-day working-capital option covers the full gap with an estimated cost of VND 229.196m over 124 days (advisory only, not a loan approval).",
        nextActionVi: "Xem giải thích AI, sau đó chọn Gửi nhu cầu vay mô phỏng hoặc Để sau.",
        nextActionEn: "Review the AI explanation, then choose Request financing or Not now."
      }
    };
  }

  // SME1338: blocked (AP-0037 Saturday 05/12 + unconfirmed AR-0054 + shortage 320,744,564)
  {
    const file = portfolioCase("SME1338", () => {});
    file.grant();
    const rm = file.port(maker);
    const s = await rm.read();
    if (mayRelease(s.advice) || !s.staff.fixedBlock) {
      throw new Error("SME1338 must stay blocked by workflow rules");
    }
    result.SME1338 = {
      status: "BLOCKED",
      caseId: "SME1338",
      planId: null,
      traceId: "SME1338/BLOCKED_REPAYMENT_GAP",
      dataFingerprint: fp("SME1338"),
      reviewVersion: null,
      approvedVersion: null,
      reviewDate: null,
      release: "blocked",
      requestLoan: false,
      shortageVnd: 320744564,
      makerId: null,
      checkerId: null,
      blockerReasonVi: "Hóa đơn AP-SME1338-0037 (383,94 triệu) đến hạn thứ Bảy 05/12/2026. Nghĩa vụ trả nợ dự kiến 372.730.564 đ nhưng khoản thu AR-SME1338-0054 (51.986.000 đ) chưa xác nhận; kể cả thu đủ vẫn thiếu 320.744.564 đ.",
      blockerReasonEn: "Bill AP-SME1338-0037 (VND 383.94m) is due Saturday 05 Dec 2026. Expected repayment is VND 372,730,564 while AR-SME1338-0054 (VND 51,986,000) is unconfirmed; even if collected, VND 320,744,564 remains uncovered.",
      nextStepsVi: "Đàm phán gia hạn nhà cung cấp (thử kịch bản 15 ngày), bổ sung giấy ĐK HKD và xác nhận nguồn trả trước khi cân nhắc vốn vay.",
      nextStepsEn: "Negotiate a supplier extension (test 15 days), provide business registration and verify repayment sources before borrowing."
    };
  }

  return result;
}
`;

const built = await build({
  stdin: { contents: driver, resolveDir: root, loader: "ts" },
  bundle: true,
  format: "esm",
  platform: "node",
  define: { "import.meta.env.VITE_USE_MOCK": '"true"' },
  write: false,
});

globalThis.location ??= { protocol: "http:", hash: "" };
const modUrl = "data:text/javascript;base64," + Buffer.from(built.outputFiles[0].text).toString("base64");
const { generateAll } = await import(modUrl);
const payload = await generateAll();
const serialized = JSON.stringify(payload, null, 2) + "\n";

if (checkOnly) {
  if (!fs.existsSync(outJson)) {
    throw new Error("verifiedAdvice.json does not exist");
  }
  const existing = fs.readFileSync(outJson, "utf8").replace(/\r\n/g, "\n");
  if (existing !== serialized) {
    throw new Error("verifiedAdvice.json does not match reproducible workflow output!");
  }
  console.log("VERIFIED: verifiedAdvice.json matches real portfolioCase workflow output (sha256=" + createHash("sha256").update(serialized).digest("hex").slice(0, 12) + ")");
} else {
  fs.writeFileSync(outJson, serialized, "utf8");
  console.log("GENERATED:", outJson, "sha256=" + createHash("sha256").update(serialized).digest("hex").slice(0, 12));
}
