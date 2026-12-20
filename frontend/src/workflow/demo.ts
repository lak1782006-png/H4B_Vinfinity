import { connect, type Actor, type Snapshot, type Plan } from "./contract.ts";

export const scenarios = ["ranked", "blocked", "no-need", "ineligible", "ai-pending", "awaiting-checker", "published", "appraisal"] as const;
export type Scenario = typeof scenarios[number];

const products: Plan[] = [
  { id: "A", label: "Bao thanh toán", limitVnd: 800000000, days: 1, ratePct: 7.5, score: 92, reason: "Đáp ứng đủ nhu cầu trong một ngày." },
  { id: "B", label: "Vốn lưu động", limitVnd: 800000000, days: 2, ratePct: 8.2, score: 87, reason: "Không cần chuyển nhượng khoản phải thu." },
  { id: "C", label: "Thấu chi", limitVnd: 600000000, days: 1, ratePct: null, score: null, reason: "Còn thiếu 200 triệu đồng." }
];

// Synthetic fixtures only. One shared instance per story, never a live fallback.
export function createDemo(scenario: Scenario = "ranked") {
  const credit = scenario !== "no-need" && scenario !== "ineligible";
  const published = scenario === "published" || scenario === "appraisal";
  const pending = scenario === "awaiting-checker";
  const f: NonNullable<Snapshot["staff"]> = {
    needVnd:scenario==="no-need"?0:800000000,
    coveragePct:credit?{A:100,B:100,C:75}:{},
    plans: credit ? structuredClone(products) : [],
    excluded: scenario === "no-need" ? [] : [{ id: "D", reason: "Thiếu tài sản bảo đảm" }],
    preferred: credit ? "A" : null, selected: credit ? "A" : null, override: "",
    blockers: scenario === "blocked" ? ["Chưa xác minh nguồn trả nợ"] : [],
    maker: published || pending ? "rm1" : null, comment: ""
  };
  const explain = () => {
    const plan = f.plans.find(p=>p.id===f.selected);
    return {
    summary: plan && { label:plan.label, limitVnd:plan.limitVnd, days:plan.days, ratePct:plan.ratePct },
    permission: {planId:f.selected, release: plan?.id === "C" ? "conditional" as const : "eligible" as const,
      requestLoan: !!plan && plan.id !== "C", shortageVnd: plan?.id === "C" ? 200000000 : 0},
    planId: f.selected, traceId: "demo-" + (f.selected ?? scenario),
    text: f.plans.find(p => p.id === f.selected)?.reason ??
      (scenario === "no-need" ? "Chưa cần vay bổ sung." : "Chưa có gói đủ điều kiện. Xem lại lịch thu tiền.")
    };
  };
  const s: Snapshot = {
    caseId: "DEMO-" + scenario, version: 1, role: "rm", consent: true,
    status: published ? "APPROVED" : pending ? "PENDING_REVIEW" : "DRAFT",
    visible: published, staff: f, advice: scenario === "ai-pending" ? null : explain(),
    loan: scenario === "appraisal" ? "UNDER_APPRAISAL" : "NONE"
  };
  return samplePort(s,explain);
}

export function samplePort(s:Snapshot, explain:()=>Snapshot["advice"],
  change?:(snapshot:Snapshot,action:import("./contract.ts").Action)=>void) {
  const f=s.staff!;
  return (actor: Actor) => connect(s.caseId, actor, async cmd => {
    if (cmd) {
      if (cmd.version !== s.version) throw new Error("Xung đột phiên bản");
      const a = cmd.action;
      switch (a.type) {
        case "RECHECK":
          // Only this synthetic case simulates a positive engine response.
          f.evidence = a.evidence.trim();
          if(!f.fixedBlock) f.blockers = [];
          s.advice = explain();
          break;
        case "SELECT":
          f.selected = a.id;
          f.override = a.id === f.preferred ? "" : a.reason.trim();
          if(s.caseId==="SME1091"){f.evidence=undefined;f.blockers=["Xác nhận lại ngày thu AR-SME1091-0061 cho phương án mới."];}
          s.advice = explain();
          break;
        case "SUBMIT": f.maker = actor.id; s.reviewVersion=s.version+1; s.status = "PENDING_REVIEW"; break;
        case "REQUEST_CHANGES": f.comment = a.comment; s.status = "CHANGES_REQUESTED"; break;
        case "REJECT": f.comment = a.comment; s.status = "REJECTED"; break;
        case "APPROVE": s.status = "APPROVED"; s.visible = true; break;
        case "WITHDRAW": s.status = "CONSENT_WITHDRAWN"; s.visible = false; s.consent = false; break;
        case "REQUEST_LOAN": s.loan = "REQUESTED"; break;
      }
      s.version++;
      change?.(structuredClone(s),a);
    }
    return structuredClone({ ...s, role: actor.role,
      staff: actor.role === "sme" || !s.consent ? null : f,
      advice: s.consent && (actor.role !== "sme" || s.visible) ? s.advice : null });
  });
}
