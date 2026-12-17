/**
 * Strongly-typed API client for CashCompass FastAPI Contract (Layers A + B + C).
 * Matches backend/schemas.py 1:1.
 */

export type Role = "rm" | "sme" | "credit_checker";
export type Persona = "hkd_owner" | "credit_reviewer";
export type ConsentType = "customer_data" | "cic_app_c1" | "cic_legal_c2";
export type RecommendationType =
  | "FINANCE"
  | "USE_EXISTING_LIMIT"
  | "PARTIAL_PLUS_OWNER"
  | "DO_NOT_BORROW_STRUCTURAL"
  | "CONDITIONAL_TERM_OUT_CHECK";
export type ReviewStatus =
  | "DRAFT"
  | "PENDING_REVIEW"
  | "APPROVED"
  | "REJECTED"
  | "CHANGES_REQUESTED"
  | "CONSENT_WITHDRAWN";

export interface HealthResponse {
  status: "ok";
  version: string;
  contract_mode: "contract_mock" | "hybrid_live";
  sqlite_available: boolean;
  demo_cases: string[];
}

export interface CaseListItem {
  sme_id: string;
  display_name: string;
  loai_hinh: string;
  nganh: string;
  pham_vi_tu_van: string;
  is_demo_case: boolean;
  demo_label: string;
  need_with_buffer_26w_vnd: number;
  review_status: ReviewStatus;
  advice_visible: boolean;
}

export interface CaseListResponse {
  total: number;
  cases: CaseListItem[];
}

export interface ConsentUpdateRequest {
  consent_type: ConsentType;
  granted: boolean;
  actor_id: string;
  note?: string;
}

export interface ConsentState {
  customer_data: boolean;
  cic_app_c1: boolean;
  cic_legal_c2: boolean;
  customer_data_updated_at: string | null;
  cic_app_c1_updated_at: string | null;
  cic_legal_c2_updated_at: string | null;
  right_to_withdraw_active: boolean;
}

export interface WeeklyCashflowPoint {
  tuan: number;
  thu_ky_vong_vnd: number;
  chi_ky_vong_vnd: number;
  so_du_cuoi_vnd: number;
  safety_buffer_vnd: number;
  ml_seasonal_overlay_vnd: number;
  cfar_p50_vnd: number;
  cfar_p90_vnd: number;
  cfar_p95_vnd: number;
}

export interface GapMetrics {
  safety_buffer_vnd: number;
  min_26w_bal_vnd: number;
  min_26w_week: number;
  first_neg_week: number | null;
  first_below_buffer_week: number | null;
  factual_deficit_26w_vnd: number;
  need_with_buffer_26w_vnd: number;
  recovery_week: number | null;
  persistent_gap_flag: boolean;
}

export interface ShapFactor {
  feature: string;
  label_vi: string;
  impact: number;
  direction: "increases_risk" | "reduces_risk";
}

export interface MLSignals {
  model_status: "contract_mock" | "trained_local_joblib";
  seasonal_overlay: {
    hidden_gap_detected: boolean;
    hidden_gap_weeks: number[];
    peak_to_trough_drop_pct: number;
    summary_vi: string;
  };
  alt_credit_risk: {
    risk_score: number;
    risk_tier: "LOW" | "MEDIUM" | "HIGH";
    priority_rank_pct: number;
    uses_cic_or_bctc: boolean;
    top_shap_factors: ShapFactor[];
  };
  anomaly_detector: {
    is_anomaly: boolean;
    anomaly_score: number;
    flags: string[];
    summary_vi: string;
  };
}

export interface ProductOption {
  product_id: string;
  provider: string;
  product_name: string;
  eligible: boolean;
  recommended_limit_vnd: number;
  interest_rate_pct: number;
  break_even_rate_pct: number | null;
  disbursement_days: number;
  coverage_pct: number;
  rejection_reasons: string[];
  notes: string;
}

export interface ChecklistItem {
  item_code: string;
  title_vi: string;
  source_product_id: string;
  mandatory: boolean;
  status: "available" | "missing" | "conditional";
}

export interface DecisionPackage {
  recommendation_type: RecommendationType;
  headline_vi: string;
  rationale_vi: string;
  primary_product: ProductOption | null;
  secondary_product: ProductOption | null;
  blended_plan: {
    is_blended: boolean;
    facilities: Record<string, unknown>[];
    owner_equity_contribution_vnd: number;
    total_covered_vnd: number;
    estimated_interest_cost_vnd: number;
  };
  vpbank_alternative: ProductOption | null;
  eligible_products: ProductOption[];
  rejected_products: ProductOption[];
  repayment_source: string;
  merged_document_checklist: ChecklistItem[];
  use_of_funds_draft: string;
  r19b_flag: boolean;
  r19b_note: string | null;
}

export interface GovernanceState {
  advice_visible: boolean;
  review_status: ReviewStatus;
  revision: number;
  input_fingerprint_sha256: string;
  frozen_fingerprint_sha256: string | null;
  pinned_scenario_id: string | null;
  fingerprint_matches: boolean;
  sla_deadline_ok: boolean;
  disbursement_days: number;
  days_until_need_date: number | null;
  maker_id: string | null;
  checker_id: string | null;
  consent: ConsentState;
}

export interface AnalyzeResponse {
  sme_id: string;
  role: Role;
  case_summary: Record<string, unknown>;
  cashflow_26w: WeeklyCashflowPoint[];
  gap_metrics: GapMetrics;
  ml_signals: MLSignals;
  decision: DecisionPackage | null;
  trace: Record<string, unknown>;
  governance: GovernanceState;
}

export interface WhatIfRequest {
  ar_delay_weeks?: number;
  revenue_shock_pct?: number;
  supplier_extension_days?: number;
  owner_equity_vnd?: number;
  note?: string;
}

export interface WhatIfResponse {
  sme_id: string;
  scenario_id: string;
  scenario_fingerprint_sha256: string;
  adjustments: Required<WhatIfRequest>;
  base_need_vnd: number;
  adjusted_need_vnd: number;
  base_recommendation: RecommendationType;
  adjusted_recommendation: RecommendationType;
  cashflow_26w: WeeklyCashflowPoint[];
  summary_vi: string;
}

export interface CallNoteParseResponse {
  sme_id: string;
  pii_masked_note: string;
  extracted_adjustments: Required<WhatIfRequest>;
  suggested_scenario_id: string;
  warnings: string[];
}

export interface LegalCitation {
  doc_id: string;
  title: string;
  article: string;
  effective_date: string;
  excerpt: string;
}

export interface ChatRequest {
  role: Role;
  persona: Persona;
  message: string;
  history?: Array<{ role: "user" | "assistant"; content: string }>;
  scenario_id?: string | null;
}

export interface ChatResponse {
  sme_id: string;
  reply: string;
  citations: LegalCitation[];
  guardrails: {
    pii_masked: boolean;
    pii_redactions: number;
    injection_blocked: boolean;
    multi_turn_scanned: boolean;
    hypothetical_quarantined: boolean;
    numbers_verified: boolean;
    pre_approval_firewall_applied: boolean;
    provider_used: string;
  };
  used_tools: string[];
}

export interface ReviewStateResponse {
  sme_id: string;
  governance: GovernanceState;
  message_vi: string;
}

export interface AuditLogResponse {
  sme_id: string;
  chain_valid: boolean;
  entries: Array<{
    seq: number;
    timestamp: string;
    actor_id: string;
    action: string;
    sme_id: string;
    payload_summary: Record<string, unknown>;
    prev_hash: string;
    entry_hash: string;
  }>;
}

export interface ReportResponse {
  sme_id: string;
  role: Role;
  generated_at: string;
  review_status: ReviewStatus;
  pinned_scenario_id: string | null;
  input_fingerprint_sha256: string;
  case_summary: Record<string, unknown>;
  gap_metrics: GapMetrics;
  decision: DecisionPackage;
  ml_signals: MLSignals;
  citations: LegalCitation[];
}

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ||
  "http://localhost:8000";

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail || `HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export const cashcompassApi = {
  baseUrl: API_BASE,
  getHealth: () => requestJson<HealthResponse>("/api/v1/health"),
  listCases: (onlyDemo = true) =>
    requestJson<CaseListResponse>(`/api/v1/cases?only_demo=${onlyDemo}`),
  analyzeCase: (smeId: string, role: Role = "rm", scenarioId?: string) => {
    const params = new URLSearchParams({ role });
    if (scenarioId) params.set("scenario_id", scenarioId);
    return requestJson<AnalyzeResponse>(`/api/v1/cases/${smeId}/analyze?${params}`);
  },
  updateConsent: (smeId: string, payload: ConsentUpdateRequest) =>
    requestJson<ReviewStateResponse>(`/api/v1/cases/${smeId}/consent`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  simulateWhatIf: (smeId: string, payload: WhatIfRequest) =>
    requestJson<WhatIfResponse>(`/api/v1/cases/${smeId}/what-if`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  parseCallNote: (smeId: string, rawNote: string, actorId = "rm_01") =>
    requestJson<CallNoteParseResponse>(`/api/v1/cases/${smeId}/call-note`, {
      method: "POST",
      body: JSON.stringify({ raw_note: rawNote, actor_id: actorId }),
    }),
  chatWithAgent: (smeId: string, payload: ChatRequest) =>
    requestJson<ChatResponse>(`/api/v1/cases/${smeId}/chat`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  submitReview: (
    smeId: string,
    payload: {
      maker_id: string;
      narrative: string;
      scenario_id?: string | null;
      prompt_hash?: string;
      rm_notes?: string;
    }
  ) =>
    requestJson<ReviewStateResponse>(`/api/v1/cases/${smeId}/review/submit`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  decideReview: (
    smeId: string,
    payload: {
      checker_id: string;
      action: "APPROVE" | "REJECT" | "REQUEST_CHANGES";
      comment?: string;
      override_sla_confirmed?: boolean;
      expected_fingerprint_sha256?: string | null;
    }
  ) =>
    requestJson<ReviewStateResponse>(`/api/v1/cases/${smeId}/review/decide`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getAuditLog: (smeId: string) =>
    requestJson<AuditLogResponse>(`/api/v1/cases/${smeId}/audit`),
  getReport: (smeId: string, role: Role = "rm") =>
    requestJson<ReportResponse>(`/api/v1/cases/${smeId}/report?role=${role}`),
};
