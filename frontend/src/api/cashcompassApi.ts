/**
 * Strongly-typed API client for CashCompass FastAPI Contract (Layers A + B + C).
 * Matches backend/schemas.py 1:1.
 */

export type Role = "rm" | "sme" | "credit_checker";
export type Persona = "hkd_owner" | "credit_reviewer";
export type ConsentType = "customer_data" | "cic_app_c1" | "cic_legal_c2";
export type RecommendationType =
  | "NO_NEED"
  | "NON_CREDIT"
  | "FINANCE"
  | "USE_EXISTING_LIMIT"
  | "PARTIAL_PLUS_OWNER"
  | "NOT_ELIGIBLE"
  | "DO_NOT_BORROW_STRUCTURAL";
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
  days_until_need_date?: number | null;
  recommendation_type?: RecommendationType | null;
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
  first_restoration_week: number | null;
  recurrence_flag: boolean;
  factual_deficit_26w_vnd: number;
  need_with_buffer_26w_vnd: number;
  recovery_week: number | null;
  persistent_gap_flag: boolean;
  need_date: string | null;
  days_until_need_date: number | null;
}

export interface ShapFactor {
  feature: string;
  label_vi: string;
  impact: number;
  direction: "increases_risk" | "reduces_risk";
}

export interface MLSignals {
  model_status: "cold_start_baseline" | "contract_mock" | "trained_local_joblib" | "not_deployed";
  lifecycle_mode?: "cold_start" | "adaptive_ml";
  gate_reason_vi?: string;
  seasonal_overlay: {
    status: "not_deployed" | "cold_start" | "adaptive";
    hidden_gap_detected: boolean;
    hidden_gap_weeks: number[];
    peak_to_trough_drop_pct: number;
    recommended_what_if_shock_pct?: number | null;
    industry_sample_size?: number | null;
    summary_vi: string;
  };
  alt_credit_risk: {
    status: "not_deployed" | "cold_start" | "adaptive";
    risk_score: number;
    risk_tier: "LOW" | "MEDIUM" | "HIGH";
    cashflow_health_score: number | null;
    priority_rank_pct: number | null;
    uses_cic_or_bctc: boolean;
    top_shap_factors: ShapFactor[];
    score_breakdown?: Array<Record<string, unknown>>;
    sensitivity_max_delta?: number | null;
  };
  anomaly_detector: {
    status: "not_deployed" | "cold_start" | "adaptive";
    method?: string | null;
    is_anomaly: boolean | null;
    anomaly_score: number | null;
    flags: string[];
    summary_vi: string;
    non_accusatory_disclaimer_vi?: string;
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
  authority_generation: number;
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

export interface NextStepPlaybook {
  capability: string;
  review_status: ReviewStatus;
  outcome: RecommendationType | null;
  status_summary_vi: string;
  option_labels_vi: Array<{ role: string; product_id: string; label_vi: string }>;
  priority_actions_vi: string[];
  fallback_options_vi: string[];
  recheck_triggers_vi: string[];
  guardrail_note_vi: string;
}

export interface AnalyzeResponse {
  sme_id: string;
  role: Role;
  case_summary: Record<string, unknown>;
  cashflow_26w: WeeklyCashflowPoint[];
  gap_metrics: GapMetrics;
  ml_signals: MLSignals;
  decision: DecisionPackage | null;
  missing_data_notices: string[];
  trace: Record<string, unknown>;
  governance: GovernanceState;
}

export interface WhatIfRequest {
  ar_delay_weeks?: number;
  revenue_shock_pct?: number;
  supplier_extension_days?: number;
  owner_equity_vnd?: number;
  invoice_id?: string | null;
  bill_id?: string | null;
  note?: string;
}

export interface WhatIfResponse {
  sme_id: string;
  scenario_id: string;
  scenario_fingerprint_sha256: string;
  adjustments: Required<WhatIfRequest>;
  base_need_vnd: number;
  adjusted_need_vnd: number;
  adjusted_need_date?: string | null;
  beyond_w26_inflows_vnd?: number;
  beyond_w26_liabilities?: Array<Record<string, unknown>>;
  selector_warnings?: string[];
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
    critic_remediated?: boolean;
    pre_approval_firewall_applied: boolean;
    cross_tenant_blocked: boolean;
    missing_data_disclosed: boolean;
    unanswered_logged: boolean;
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

const API_BASE_STORAGE_KEY = "cc.api_base_url";

function normalizeApiBaseUrl(raw: string): string {
  return raw
    .trim()
    .replace(/\/+$/, "")
    .replace(/\/api(?:\/v1)?$/i, "");
}

export function getApiBaseUrl(): string {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      const saved = window.localStorage.getItem(API_BASE_STORAGE_KEY);
      if (saved && saved.trim()) {
        const norm = normalizeApiBaseUrl(saved);
        if (norm) return norm;
      }
    }
  } catch {
    // Ignore storage access errors in restricted browsing contexts
  }
  const envUrl = import.meta.env.VITE_API_BASE_URL as string | undefined;
  if (envUrl && envUrl.trim()) {
    const norm = normalizeApiBaseUrl(envUrl);
    if (norm) return norm;
  }
  return "http://localhost:8000";
}

export function setApiBaseUrl(url: string): string {
  const norm = normalizeApiBaseUrl(url);
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      if (norm) window.localStorage.setItem(API_BASE_STORAGE_KEY, norm);
      else window.localStorage.removeItem(API_BASE_STORAGE_KEY);
    }
  } catch {
    // Ignore storage access errors
  }
  return getApiBaseUrl();
}

export interface ApiRequestOptions {
  actorSmeId?: string;
  idempotencyKey?: string;
}

function buildHeaders(opts?: ApiRequestOptions): Record<string, string> {
  const headers: Record<string, string> = {};
  if (opts?.actorSmeId) headers["X-Actor-SME-ID"] = opts.actorSmeId;
  if (opts?.idempotencyKey) headers["Idempotency-Key"] = opts.idempotencyKey;
  return headers;
}

function formatErrorDetail(detail: unknown, status: number): string {
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const msgs = detail
      .map((item) =>
        item && typeof item === "object" && "msg" in item
          ? String((item as { msg: unknown }).msg)
          : JSON.stringify(item)
      )
      .filter(Boolean);
    if (msgs.length > 0) return msgs.join("; ");
  }
  return `HTTP ${status}`;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const mergedHeaders = {
    ...(init?.body != null ? { "Content-Type": "application/json" } : {}),
    ...(init?.headers ?? {}),
  };
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    headers: mergedHeaders,
  });
  const contentType = res.headers.get("content-type") || "";
  if (!res.ok) {
    if (contentType.includes("application/json")) {
      const body = await res.json().catch(() => null);
      const detail =
        body && typeof body === "object" && "detail" in body
          ? (body as { detail: unknown }).detail
          : res.statusText;
      throw new Error(formatErrorDetail(detail, res.status));
    }
    throw new Error(`HTTP ${res.status}: ${res.statusText || "Request failed"}`);
  }
  if (!contentType.includes("application/json")) {
    throw new Error("Máy chủ không trả về JSON hợp lệ (content-type không đúng).");
  }
  const parsed: unknown = await res.json().catch(() => null);
  if (parsed === null || typeof parsed !== "object") {
    throw new Error("Phản hồi JSON từ máy chủ không hợp lệ.");
  }
  return parsed as T;
}

export const cashcompassApi = {
  get baseUrl() {
    return getApiBaseUrl();
  },
  getHealth: () => requestJson<HealthResponse>("/api/v1/health"),
  listCases: (onlyDemo = true, role: Role = "rm", opts?: ApiRequestOptions) =>
    requestJson<CaseListResponse>(
      `/api/v1/cases?only_demo=${onlyDemo}&role=${encodeURIComponent(role)}`,
      { headers: buildHeaders(opts) }
    ),
  analyzeCase: (smeId: string, role: Role = "rm", scenarioId?: string, opts?: ApiRequestOptions) => {
    const params = new URLSearchParams({ role });
    if (scenarioId) params.set("scenario_id", scenarioId);
    return requestJson<AnalyzeResponse>(
      `/api/v1/cases/${encodeURIComponent(smeId)}/analyze?${params}`,
      { headers: buildHeaders(opts) }
    );
  },
  updateConsent: (smeId: string, payload: ConsentUpdateRequest, opts?: ApiRequestOptions) =>
    requestJson<ReviewStateResponse>(
      `/api/v1/cases/${encodeURIComponent(smeId)}/consent`,
      {
        method: "POST",
        headers: buildHeaders(opts),
        body: JSON.stringify(payload),
      }
    ),
  simulateWhatIf: (smeId: string, payload: WhatIfRequest, role: Role, opts?: ApiRequestOptions) =>
    requestJson<WhatIfResponse>(
      `/api/v1/cases/${encodeURIComponent(smeId)}/what-if?role=${encodeURIComponent(role)}`,
      {
        method: "POST",
        headers: buildHeaders(opts),
        body: JSON.stringify(payload),
      }
    ),
  parseCallNote: (
    smeId: string,
    rawNote: string,
    actorId = "rm_01",
    role: Role = "rm",
    opts?: ApiRequestOptions
  ) =>
    requestJson<CallNoteParseResponse>(
      `/api/v1/cases/${encodeURIComponent(smeId)}/call-note?role=${encodeURIComponent(role)}`,
      {
        method: "POST",
        headers: buildHeaders(opts),
        body: JSON.stringify({ raw_note: rawNote, actor_id: actorId }),
      }
    ),
  chatWithAgent: (smeId: string, payload: ChatRequest, opts?: ApiRequestOptions) =>
    requestJson<ChatResponse>(
      `/api/v1/cases/${encodeURIComponent(smeId)}/chat`,
      {
        method: "POST",
        headers: buildHeaders(opts),
        body: JSON.stringify(payload),
      }
    ),
  submitReview: (
    smeId: string,
    payload: {
      maker_id: string;
      narrative: string;
      scenario_id?: string | null;
      prompt_hash?: string;
      rm_notes?: string;
      r19b_a01_verified?: boolean;
    },
    opts?: ApiRequestOptions
  ) =>
    requestJson<ReviewStateResponse>(
      `/api/v1/cases/${encodeURIComponent(smeId)}/review/submit`,
      {
        method: "POST",
        headers: buildHeaders(opts),
        body: JSON.stringify(payload),
      }
    ),
  decideReview: (
    smeId: string,
    payload: {
      checker_id: string;
      action: "APPROVE" | "REJECT" | "REQUEST_CHANGES";
      comment?: string;
      override_sla_confirmed?: boolean;
      r19b_a01_verified?: boolean;
      review_date?: string | null;
      expected_fingerprint_sha256?: string | null;
      expected_authority_generation?: number | null;
    },
    opts?: ApiRequestOptions
  ) =>
    requestJson<ReviewStateResponse>(
      `/api/v1/cases/${encodeURIComponent(smeId)}/review/decide`,
      {
        method: "POST",
        headers: buildHeaders(opts),
        body: JSON.stringify(payload),
      }
    ),
  getAuditLog: (smeId: string, role: Role = "rm", opts?: ApiRequestOptions) =>
    requestJson<AuditLogResponse>(
      `/api/v1/cases/${encodeURIComponent(smeId)}/audit?role=${encodeURIComponent(role)}`,
      { headers: buildHeaders(opts) }
    ),
  getReport: (smeId: string, role: Role = "rm", opts?: ApiRequestOptions) =>
    requestJson<ReportResponse>(
      `/api/v1/cases/${encodeURIComponent(smeId)}/report?role=${encodeURIComponent(role)}`,
      { headers: buildHeaders(opts) }
    ),
};
