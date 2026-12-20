import type { AnalyzeResponse, Role, ReviewStatus } from "../api/cashcompassApi.ts";
export type { Role };

export type Actor = { role: Role; id: string };
export type Plan = {
  id: string; label: string; limitVnd: number; days: number;
  ratePct: number | null; score: number | null; reason: string; costVnd?:number; usageDays?:number;
};
export type Permission = {
  planId: string | null;
  release: "eligible" | "conditional" | "blocked";
  requestLoan: boolean;
  shortageVnd: number | null;
};
export type Advice = { permission?: Permission; planId: string | null; text: string; traceId: string; summary?: { label:string; limitVnd:number; days:number; ratePct:number|null; costVnd?:number; usageDays?:number; source?:string; risk?:string } };
export type Snapshot = {
  caseId: string; version: number; reviewVersion?:number; role: Role; status: ReviewStatus;
  consent: boolean; visible: boolean; advice: Advice | null;
  loan: "NONE" | "REQUESTED" | "UNDER_APPRAISAL";
  staff: null | {
    plans: Plan[]; excluded: { id: string; reason: string }[];
    preferred: string | null; selected: string | null; override: string;
    blockers: string[]; maker: string | null; comment: string; evidence?: string;
    needVnd?: number; coveragePct?: Record<string,number>;
    fixedBlock?: boolean;
  };
};
export type Action =
  | { type: "RECHECK"; evidence: string }
  | { type: "SELECT"; id: string; reason: string }
  | { type: "SUBMIT"; verified: true }
  | { type: "APPROVE" | "REQUEST_CHANGES" | "REJECT"; comment: string; reviewDate?: string }
  | { type: "REQUEST_LOAN"; confirmed: true }
  | { type: "WITHDRAW" };

export interface WorkflowPort {
  read(): Promise<Snapshot>;
  send(version: number, action: Action): Promise<Snapshot>;
}

function check(ok: unknown, message: string): asserts ok {
  if (!ok) throw new Error(message);
}
const nonempty = (x: unknown) => typeof x === "string" && !!x.trim();
const amount = (x: number) => Number.isSafeInteger(x) && x >= 0;
const optionalNumber = (x: number | null) => x === null || Number.isFinite(x);

// Only map products. The server owns scoring, eligibility and the primary choice.
export function v3Ranking(input: AnalyzeResponse) {
  const d = input.decision;
  if (input.role === "sme" || !d || !input.governance.consent.customer_data) return null;
  return {
    plans: d.eligible_products.map(p => {
      check(p.eligible, "Sản phẩm không hợp lệ trong danh sách xếp hạng");
      return { id: p.product_id, label: p.product_name, limitVnd: p.recommended_limit_vnd,
        days: p.disbursement_days, ratePct: p.interest_rate_pct, score: null, reason: p.notes };
    }),
    excluded: d.rejected_products.map(p => ({ id: p.product_id, reason: p.rejection_reasons.join(" · ") })),
    preferred: d.primary_product?.product_id ?? null,
    combined: d.blended_plan.is_blended ? d.blended_plan : null,
    kind: d.recommendation_type
  };
}

export function parseSnapshot(raw: unknown, role: Role, caseId: string): Snapshot {
  const s = raw as Snapshot;
  check(s && nonempty(caseId) && s.caseId === caseId && s.role === role && amount(s.version), "Sai hồ sơ, vai trò hoặc phiên bản");
  check(["rm","sme","credit_checker"].includes(role) &&
    ["DRAFT","PENDING_REVIEW","APPROVED","REJECTED","CHANGES_REQUESTED","CONSENT_WITHDRAWN"].includes(s.status)
    && ["NONE","REQUESTED","UNDER_APPRAISAL"].includes(s.loan), "Trạng thái không hợp lệ");
  check(typeof s.consent === "boolean" && typeof s.visible === "boolean", "Thiếu quyền");
  check(!s.visible || (s.consent && s.status === "APPROVED" && s.advice), "Chưa được phát hành");
  check(s.status !== "CONSENT_WITHDRAWN" || !s.consent, "Quyền đã bị rút");
  if (!s.consent || role === "sme") {
    check(s.staff === null && (s.visible || s.advice === null), "Lộ thông tin nội bộ");
  } else {
    const f = s.staff;
    check(f && Array.isArray(f.plans) && Array.isArray(f.excluded) &&
      Array.isArray(f.blockers) && f.blockers.every(nonempty), "Thiếu dữ liệu xác minh");
    const ids = new Set<string>();
    for (const p of f.plans) {
      check(nonempty(p.id) && !ids.has(p.id) && nonempty(p.label) && amount(p.limitVnd)
        && amount(p.days) && optionalNumber(p.ratePct) && optionalNumber(p.score)
        && typeof p.reason === "string", "Sai dữ liệu sản phẩm");
      ids.add(p.id);
    }
    check(f.excluded.every(p => nonempty(p.id) && !ids.has(p.id) && nonempty(p.reason)), "Sai danh sách loại");
    check([f.preferred, f.selected].every(id => id === null || ids.has(id)), "Chọn sai sản phẩm");
    check(typeof f.comment === "string" && typeof f.override === "string"
      && (f.maker === null || nonempty(f.maker)), "Sai thông tin kiểm duyệt");
    check((f.selected === null) === (f.preferred === null), "Thiếu gói được chọn");
    check(f.selected === f.preferred || nonempty(f.override), "Thiếu lý do đổi gói");
    check(f.evidence === undefined || nonempty(f.evidence), "Thiếu căn cứ xác minh");
    check(f.needVnd===undefined || amount(f.needVnd), "Sai nhu cầu vốn");
    if(f.coveragePct!==undefined)check(f.coveragePct && typeof f.coveragePct==="object" &&
      Object.entries(f.coveragePct).every(([id,n])=>ids.has(id)&&Number.isFinite(n)&&n>=0&&n<=100),"Sai tỷ lệ đáp ứng");
    const selected = f.plans.find(p=>p.id===f.selected);
    const details = s.advice?.summary;
    if (details) check(selected && selected.label===details.label && selected.limitVnd===details.limitVnd &&
      selected.ratePct===details.ratePct && selected.days===details.days, "Tóm tắt không khớp phương án");
    check(!s.advice || s.advice.planId === f.selected, "AI giải thích sai gói");
    if (["PENDING_REVIEW","APPROVED"].includes(s.status))
      check(f.maker && s.advice && !f.blockers.length, "Bản trình duyệt chưa đủ điều kiện");
  }
  if (s.advice !== null) check(nonempty(s.advice.text) && nonempty(s.advice.traceId)
    && (s.advice.planId === null || nonempty(s.advice.planId)), "Thiếu căn cứ AI");
  const permission = s.advice?.permission;
  if (permission !== undefined) check(permission && permission.planId === s.advice?.planId &&
    ["eligible", "conditional", "blocked"].includes(permission.release) &&
    typeof permission.requestLoan === "boolean" && (permission.shortageVnd === null || amount(permission.shortageVnd)) &&
    (!permission.requestLoan || (permission.release === "eligible" && permission.shortageVnd === 0 && !!permission.planId)),
    "Quyền không khớp phương án");
  check(!s.visible || mayRelease(s.advice), "Thiếu quyền phát hành");
  const detail = s.advice?.summary;
  if (detail) check(s.advice?.planId && nonempty(detail.label) && amount(detail.limitVnd)
    && amount(detail.days) && optionalNumber(detail.ratePct), "Sai tóm tắt");
  return s;
}

export function mayRelease(advice: Advice | null) {
  const p = advice?.permission;
  if (!p || p.planId !== advice?.planId) return false;
  if (p.release === "conditional") return p.requestLoan === false && p.shortageVnd !== null && p.shortageVnd > 0;
  return p.release === "eligible" && (advice.planId === null ? !p.requestLoan : p.shortageVnd === 0);
}

export function mayRequest(s: Snapshot) {
  return s.consent && s.visible && s.status === "APPROVED" && s.loan === "NONE" &&
    !!s.advice?.planId && mayRelease(s.advice) && s.advice.permission?.requestLoan === true;
}

export function guard(s: Snapshot, actor: Actor, a: Action) {
  check(actor.role === s.role && nonempty(actor.id) && s.consent, "Không có quyền");
  if (a.type === "WITHDRAW") return check(actor.role === "sme", "Chỉ SME rút quyền");
  if (a.type === "REQUEST_LOAN") return check(actor.role === "sme" && s.visible &&
    mayRequest(s) && a.confirmed === true, "Không thể gửi nhu cầu");
  const f = s.staff;
  check(f, "Thiếu hồ sơ nội bộ");
  if (a.type === "SELECT" || a.type === "SUBMIT" || a.type === "RECHECK") {
    check(actor.role === "rm" && ["DRAFT","CHANGES_REQUESTED"].includes(s.status), "Bản đã khóa");
    if (a.type === "RECHECK") return check(f.blockers.length && nonempty(a.evidence), "Cần bổ sung căn cứ");
    if (a.type === "SELECT") return check(f.preferred && f.plans.some(p => p.id === a.id)
      && (a.id === f.preferred || nonempty(a.reason)), "Gói bị loại hoặc thiếu lý do");
    return check(a.verified === true && !f.blockers.length && mayRelease(s.advice) && s.advice && f.selected === s.advice.planId, "Cần xác minh hoặc chờ AI");
  }
  check(actor.role === "credit_checker" && s.status === "PENDING_REVIEW" && f.maker &&
    f.maker !== actor.id && ["APPROVE","REJECT","REQUEST_CHANGES"].includes(a.type)
    && (a.type === "APPROVE" ? mayRelease(s.advice) && !f.blockers.length : nonempty(a.comment)), "Không thể kiểm duyệt");
}

// Transport is injected by the integration layer. Never silently switch to demo data.
export function connect(caseId: string, actor: Actor,
  transport: (command?: { version: number; action: Action }) => Promise<unknown>): WorkflowPort {
  const decode = (raw: unknown) => parseSnapshot(raw, actor.role, caseId);
  return {
    read: async () => decode(await transport()),
    async send(version, action) {
      const current = decode(await transport());
      check(current.version === version, "Hồ sơ đã thay đổi, hãy tải lại");
      guard(current, actor, action);
      const next = decode(await transport({ version, action }));
      check(next.version > version, "Máy chủ chưa xác nhận phiên bản mới");
      return next;
    }
  };
}
