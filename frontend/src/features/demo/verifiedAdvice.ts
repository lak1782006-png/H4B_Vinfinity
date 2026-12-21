import rawCases from "../../../scripts/cases.json";
import type { AnalyzeResponse } from "../../api/cashcompassApi";
import { computeMockFingerprint } from "./mockAdapter";
import verifiedJson from "./verifiedAdvice.json";

export type VerifiedAdviceFields = {
  optionLabelVi: string;
  optionLabelEn: string;
  reasonVi: string;
  reasonEn: string;
  needVnd: number;
  coverageVnd: number | null;
  coveragePct: number | null;
  shortageVnd: number | null;
  ratePct: number | null;
  disbursementDays: number | null;
  costVnd: number | null;
  usageDays: number | null;
  repaymentSourceVi: string;
  repaymentSourceEn: string;
  riskVi: string;
  riskEn: string;
  conditionsVi: string;
  conditionsEn: string;
  aiExplanationVi: string;
  aiExplanationEn: string;
  nextActionVi: string;
  nextActionEn: string;
};

export type VerifiedAdviceRecord =
  | {
      status: "APPROVED";
      caseId: string;
      planId: string | null;
      traceId: string;
      dataFingerprint: string;
      reviewVersion: number;
      approvedVersion: number;
      reviewDate: string;
      release: "eligible" | "conditional";
      requestLoan: boolean;
      shortageVnd: number | null;
      makerId: string;
      checkerId: string;
      fields: VerifiedAdviceFields;
    }
  | {
      status: "BLOCKED";
      caseId: string;
      planId: null;
      traceId: string;
      dataFingerprint: string;
      reviewVersion: null;
      approvedVersion: null;
      reviewDate: null;
      release: "blocked";
      requestLoan: false;
      shortageVnd: number | null;
      makerId: null;
      checkerId: null;
      blockerReasonVi: string;
      blockerReasonEn: string;
      nextStepsVi: string;
      nextStepsEn: string;
      conflictDates?: { data: string; legacyRule: string };
    };

const CASES = rawCases as unknown as Record<string, AnalyzeResponse>;
const RECORDS = verifiedJson as unknown as Record<string, VerifiedAdviceRecord>;

export function computeCaseDataFingerprint(id: string): string | null {
  const c = CASES[id];
  if (!c) return null;
  return computeMockFingerprint(
    JSON.stringify([
      c.sme_id,
      c.gap_metrics,
      c.case_summary.pham_vi_tu_van,
      c.decision?.recommendation_type,
      c.decision?.primary_product?.product_id ?? null,
      c.cashflow_26w.map((w) => [
        w.tuan,
        w.thu_ky_vong_vnd,
        w.chi_ky_vong_vnd,
        w.so_du_cuoi_vnd,
      ]),
    ]),
  );
}

/**
 * Runtime guard for independent SME demo advice.
 * Returns null if consent is missing, case unknown, trace missing, or data fingerprint mismatches.
 * Never falls back to a different plan or runs Checker on behalf of the viewer.
 */
export function readVerifiedSmeAdvice(
  id: string,
  hasBothConsents: boolean,
): VerifiedAdviceRecord | null {
  if (!hasBothConsents) return null;
  const rec = RECORDS[id];
  const expectedFp = computeCaseDataFingerprint(id);
  if (!rec || !expectedFp || rec.caseId !== id) return null;
  if (rec.dataFingerprint !== expectedFp || !rec.traceId) return null;
  if (rec.status === "APPROVED") {
    if (rec.release === "eligible") {
      if (rec.planId === null ? rec.requestLoan : rec.shortageVnd !== 0) return null;
    } else if (rec.release === "conditional") {
      if (rec.requestLoan || rec.shortageVnd === null || rec.shortageVnd <= 0) return null;
    } else {
      return null;
    }
  }
  return rec;
}
