"""Pydantic v2 API Contract schemas for CashCompass (Layers A + B + C).

Designed under D-11 (API-Contract-First) so Frontend teammates can build against
stable Swagger `/docs` schemas while `src/core/`, `src/ml/`, and `src/agent/` are
incrementally wired behind the endpoints.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class RoleEnum(str, Enum):
    RM = "rm"
    SME = "sme"
    CREDIT_CHECKER = "credit_checker"


class PersonaEnum(str, Enum):
    HKD_OWNER = "hkd_owner"
    CREDIT_REVIEWER = "credit_reviewer"


class ConsentTypeEnum(str, Enum):
    CUSTOMER_DATA = "customer_data"
    CIC_APP_C1 = "cic_app_c1"
    CIC_LEGAL_C2 = "cic_legal_c2"


class RecommendationTypeEnum(str, Enum):
    NO_NEED = "NO_NEED"
    NON_CREDIT = "NON_CREDIT"
    FINANCE = "FINANCE"
    USE_EXISTING_LIMIT = "USE_EXISTING_LIMIT"
    PARTIAL_PLUS_OWNER = "PARTIAL_PLUS_OWNER"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    DO_NOT_BORROW_STRUCTURAL = "DO_NOT_BORROW_STRUCTURAL"


class ReviewStatusEnum(str, Enum):
    DRAFT = "DRAFT"
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    CONSENT_WITHDRAWN = "CONSENT_WITHDRAWN"


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    version: str = "0.1.0-contract"
    contract_mode: Literal["contract_mock", "hybrid_live"] = "contract_mock"
    sqlite_available: bool
    demo_cases: list[str]


class CaseListItem(BaseModel):
    sme_id: str
    display_name: str
    loai_hinh: str
    nganh: str
    pham_vi_tu_van: str
    is_demo_case: bool = True
    demo_label: str = ""
    need_with_buffer_26w_vnd: int
    days_until_need_date: int | None = None
    recommendation_type: RecommendationTypeEnum | None = None
    review_status: ReviewStatusEnum
    advice_visible: bool


class CaseListResponse(BaseModel):
    total: int
    cases: list[CaseListItem]


class ConsentUpdateRequest(BaseModel):
    consent_type: ConsentTypeEnum
    granted: bool
    actor_id: str = Field(..., min_length=1, examples=["sme_owner_01"])
    note: str = ""


class ConsentState(BaseModel):
    customer_data: bool = False
    cic_app_c1: bool = False
    cic_legal_c2: bool = False
    customer_data_updated_at: str | None = None
    cic_app_c1_updated_at: str | None = None
    cic_legal_c2_updated_at: str | None = None
    right_to_withdraw_active: bool = True


class WeeklyCashflowPoint(BaseModel):
    tuan: int = Field(..., ge=1, le=26)
    thu_ky_vong_vnd: int
    chi_ky_vong_vnd: int
    so_du_cuoi_vnd: int
    safety_buffer_vnd: int
    # Layer B (D-10 Local ML Seasonal Forecaster)
    ml_seasonal_overlay_vnd: int
    # Layer A (Monte Carlo CFaR)
    cfar_p50_vnd: int
    cfar_p90_vnd: int
    cfar_p95_vnd: int


class GapMetrics(BaseModel):
    safety_buffer_vnd: int
    min_26w_bal_vnd: int
    min_26w_week: int
    first_neg_week: int | None = None
    first_below_buffer_week: int | None = None
    first_restoration_week: int | None = None
    recurrence_flag: bool = False
    factual_deficit_26w_vnd: int
    need_with_buffer_26w_vnd: int
    recovery_week: int | None = None
    persistent_gap_flag: bool = False
    need_date: str | None = None
    days_until_need_date: int | None = None


class ShapFactor(BaseModel):
    feature: str
    label_vi: str
    impact: float
    direction: Literal["increases_risk", "reduces_risk"]


class AltCreditRiskSignal(BaseModel):
    status: Literal["not_deployed", "cold_start", "adaptive"] = "cold_start"
    risk_score: float = Field(..., ge=0.0, le=1.0)
    risk_tier: Literal["LOW", "MEDIUM", "HIGH"]
    cashflow_health_score: float | None = Field(default=None, ge=0.0, le=100.0)
    priority_rank_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    uses_cic_or_bctc: bool = False
    top_shap_factors: list[ShapFactor] = Field(default_factory=list)
    score_breakdown: list[dict[str, Any]] = Field(default_factory=list)
    sensitivity_max_delta: float | None = None


class SeasonalOverlaySignal(BaseModel):
    status: Literal["not_deployed", "cold_start", "adaptive"] = "cold_start"
    hidden_gap_detected: bool
    hidden_gap_weeks: list[int] = Field(default_factory=list)
    peak_to_trough_drop_pct: float
    recommended_what_if_shock_pct: float | None = None
    industry_sample_size: int | None = None
    summary_vi: str


class AnomalySignal(BaseModel):
    status: Literal["not_deployed", "cold_start", "adaptive"] = "not_deployed"
    method: str | None = None
    is_anomaly: bool | None = None
    anomaly_score: float | None = None
    flags: list[str] = Field(default_factory=list)
    summary_vi: str
    non_accusatory_disclaimer_vi: str = (
        "Dấu hiệu bất thường chỉ phục vụ RM xác minh bổ sung, không phải kết luận gian lận."
    )


class MLSignals(BaseModel):
    """Layer B (D-13): Unified Cold-Start -> Adaptive ML Lifecycle (§9.3C compliant)."""

    model_status: Literal[
        "cold_start_baseline", "contract_mock", "trained_local_joblib", "not_deployed"
    ] = "cold_start_baseline"
    lifecycle_mode: Literal["cold_start", "adaptive_ml"] = "cold_start"
    gate_reason_vi: str = ""
    seasonal_overlay: SeasonalOverlaySignal
    alt_credit_risk: AltCreditRiskSignal
    anomaly_detector: AnomalySignal


class ProductOption(BaseModel):
    product_id: str
    provider: str
    product_name: str
    eligible: bool
    recommended_limit_vnd: int
    interest_rate_pct: float
    break_even_rate_pct: float | None = None
    disbursement_days: int
    coverage_pct: float
    rejection_reasons: list[str] = Field(default_factory=list)
    notes: str = ""


class BlendedFacilityPlan(BaseModel):
    """Layer A (R-18 SciPy MILP) + B4 Multi-Facility Residual Stacking."""

    is_blended: bool = False
    facilities: list[dict[str, Any]] = Field(default_factory=list)
    owner_equity_contribution_vnd: int = 0
    total_covered_vnd: int = 0
    estimated_interest_cost_vnd: int = 0


class ChecklistItem(BaseModel):
    item_code: str
    title_vi: str
    source_product_id: str
    mandatory: bool = True
    status: Literal["available", "missing", "conditional"] = "missing"


class DecisionPackage(BaseModel):
    recommendation_type: RecommendationTypeEnum
    headline_vi: str
    rationale_vi: str
    primary_product: ProductOption | None = None
    secondary_product: ProductOption | None = None
    blended_plan: BlendedFacilityPlan
    vpbank_alternative: ProductOption | None = None
    eligible_products: list[ProductOption] = Field(default_factory=list)
    rejected_products: list[ProductOption] = Field(default_factory=list)
    repayment_source: str
    merged_document_checklist: list[ChecklistItem] = Field(default_factory=list)
    use_of_funds_draft: str
    r19b_flag: bool = False
    r19b_note: str | None = None


class GovernanceState(BaseModel):
    """Layer C (B1-B5): Consent, Maker-Checker, Re-Masking, and Locking."""

    advice_visible: bool
    review_status: ReviewStatusEnum
    revision: int = 1
    authority_generation: int = 1
    input_fingerprint_sha256: str
    frozen_fingerprint_sha256: str | None = None
    pinned_scenario_id: str | None = None
    fingerprint_matches: bool = True
    sla_deadline_ok: bool = True
    disbursement_days: int = 3
    days_until_need_date: int | None = None
    maker_id: str | None = None
    checker_id: str | None = None
    consent: ConsentState


class AnalyzeResponse(BaseModel):
    sme_id: str
    role: RoleEnum
    case_summary: dict[str, Any]
    cashflow_26w: list[WeeklyCashflowPoint]
    gap_metrics: GapMetrics
    ml_signals: MLSignals
    decision: DecisionPackage | None = None
    missing_data_notices: list[str] = Field(default_factory=list)
    trace: dict[str, Any]
    governance: GovernanceState


class WhatIfRequest(BaseModel):
    ar_delay_weeks: int = Field(default=0, ge=0, le=12)
    revenue_shock_pct: float = Field(default=0.0, ge=-50.0, le=50.0)
    supplier_extension_days: int = Field(default=0, ge=0, le=90)
    owner_equity_vnd: int = Field(default=0, ge=0, le=500_000_000_000)
    invoice_id: str | None = Field(default=None, max_length=64)
    bill_id: str | None = Field(default=None, max_length=64)
    note: str = Field(default="", max_length=2000)


class WhatIfResponse(BaseModel):
    sme_id: str
    scenario_id: str
    scenario_fingerprint_sha256: str
    adjustments: WhatIfRequest
    base_need_vnd: int
    adjusted_need_vnd: int
    adjusted_need_date: str | None = None
    beyond_w26_inflows_vnd: int = 0
    beyond_w26_liabilities: list[dict[str, Any]] = Field(default_factory=list)
    selector_warnings: list[str] = Field(default_factory=list)
    base_recommendation: RecommendationTypeEnum
    adjusted_recommendation: RecommendationTypeEnum
    cashflow_26w: list[WeeklyCashflowPoint]
    summary_vi: str


class CallNoteParseRequest(BaseModel):
    raw_note: str = Field(..., min_length=1)
    actor_id: str = Field(default="rm_01", min_length=1)


class CallNoteParseResponse(BaseModel):
    sme_id: str
    pii_masked_note: str
    extracted_adjustments: WhatIfRequest
    suggested_scenario_id: str
    warnings: list[str] = Field(default_factory=list)


class LegalCitation(BaseModel):
    doc_id: str
    title: str
    article: str
    effective_date: str
    excerpt: str


class GuardrailReport(BaseModel):
    pii_masked: bool = True
    pii_redactions: int = 0
    injection_blocked: bool = False
    multi_turn_scanned: bool = True
    hypothetical_quarantined: bool = True
    numbers_verified: bool = True
    critic_remediated: bool = False
    pre_approval_firewall_applied: bool = False
    cross_tenant_blocked: bool = False
    missing_data_disclosed: bool = False
    unanswered_logged: bool = False
    provider_used: Literal["contract_mock", "gemini", "openai", "deterministic_fallback"] = (
        "contract_mock"
    )


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    role: RoleEnum = RoleEnum.RM
    persona: PersonaEnum = PersonaEnum.CREDIT_REVIEWER
    message: str = Field(..., min_length=1, max_length=4000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=20)
    scenario_id: str | None = Field(default=None, max_length=64)
    lang: Literal["vi", "en"] = "vi"
    sme_self_service_consent: bool = False


class ChatResponse(BaseModel):
    sme_id: str
    reply: str
    citations: list[LegalCitation] = Field(default_factory=list)
    guardrails: GuardrailReport
    used_tools: list[str] = Field(default_factory=list)


class SubmitReviewRequest(BaseModel):
    maker_id: str = Field(..., min_length=1, max_length=64, examples=["rm_an_01"])
    scenario_id: str | None = Field(default=None, max_length=64)
    narrative: str = Field(..., min_length=1, max_length=8000)
    prompt_hash: str = Field(default="contract-prompt-v1", max_length=128)
    rm_notes: str = Field(default="", max_length=4000)
    r19b_a01_verified: bool = False


class ReviewDecisionRequest(BaseModel):
    checker_id: str = Field(..., min_length=1, max_length=64, examples=["checker_binh_02"])
    action: Literal["APPROVE", "REJECT", "REQUEST_CHANGES"]
    comment: str = Field(default="", max_length=4000)
    override_sla_confirmed: bool = False
    r19b_a01_verified: bool = False
    review_date: date | None = None
    expected_fingerprint_sha256: str | None = None
    expected_authority_generation: int | None = None


class ReviewStateResponse(BaseModel):
    sme_id: str
    governance: GovernanceState
    message_vi: str


class AuditEntry(BaseModel):
    seq: int
    timestamp: str
    actor_id: str
    action: str
    sme_id: str
    payload_summary: dict[str, Any]
    prev_hash: str
    entry_hash: str


class AuditLogResponse(BaseModel):
    sme_id: str
    chain_valid: bool
    entries: list[AuditEntry]


class ReportResponse(BaseModel):
    sme_id: str
    role: RoleEnum
    generated_at: str
    review_status: ReviewStatusEnum
    pinned_scenario_id: str | None = None
    input_fingerprint_sha256: str
    case_summary: dict[str, Any]
    gap_metrics: GapMetrics
    decision: DecisionPackage
    ml_signals: MLSignals
    citations: list[LegalCitation]


class GuideChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., max_length=800)


class GuideActionItem(BaseModel):
    label: str
    hash: str


class GuideChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    route: str = Field(default="#overview", max_length=120)
    active_case_id: str | None = Field(default=None, max_length=32)
    role: RoleEnum = RoleEnum.RM
    lang: Literal["vi", "en"] = "vi"
    history: list[GuideChatTurn] = Field(default_factory=list, max_length=8)


class GuideChatResponse(BaseModel):
    reply: str
    suggested_actions: list[GuideActionItem] = Field(default_factory=list)
    escalate_cskh: bool = False
    provider_used: str = "deterministic_fallback"
    pii_redacted: bool = False
