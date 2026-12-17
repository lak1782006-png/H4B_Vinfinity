"""FastAPI entry point and v1 API Contract for CashCompass (Team VINfinity)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from typing import Annotated, Any

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.mock_data import DEMO_CASE_SPECS, LEGAL_CORPUS_SAMPLE
from backend.schemas import (
    AltCreditRiskSignal,
    AnalyzeResponse,
    AnomalySignal,
    AuditLogResponse,
    CallNoteParseRequest,
    CallNoteParseResponse,
    CaseListItem,
    CaseListResponse,
    ChatRequest,
    ChatResponse,
    ConsentUpdateRequest,
    GapMetrics,
    GuardrailReport,
    HealthResponse,
    MLSignals,
    ReportResponse,
    ReviewDecisionRequest,
    ReviewStateResponse,
    ReviewStatusEnum,
    RoleEnum,
    SeasonalOverlaySignal,
    SubmitReviewRequest,
    WeeklyCashflowPoint,
    WhatIfRequest,
    WhatIfResponse,
)
from backend.state import (
    build_missing_data_notices,
    detect_missing_data_or_rate_guarantee_query,
    find_approval_violations,
    hash_request_payload,
    mask_pii_first,
    mask_sme_decision,
    sanitize_pre_approval_reply,
    scan_cross_sme_leakage,
    scan_multi_turn_injection,
    store,
    utc_now_iso,
)
from src.core.cashflow import (
    compute_cashflow_26w,
    compute_working_capital_metrics,
    simulate_what_if_cashflow,
)
from src.core.data_loader import (
    DEMO_ORDER,
    case_exists,
    list_case_ids,
    load_case_bundle,
    load_products,
    sqlite_available,
)
from src.core.governance import collect_allowed_numbers, verify_numbers
from src.core.params import get_methodology_metadata
from src.core.policy import evaluate_decision

app = FastAPI(
    title="CashCompass API — Team VINfinity (Hack4Biz 2026 Round 2)",
    version="0.1.0-contract",
    description=(
        "API Contract (D-11) covering Layer A (BRD Deterministic Core), "
        "Layer B (D-10 Local ML + Versioned Legal RAG), and Layer C (Red-Team B2-B5 Governance)."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def observability_and_rate_limit_middleware(request: Request, call_next: Any) -> Any:
    started = time.perf_counter()
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]

    if request.url.path.startswith("/api/v1/"):
        try:
            limit = int(os.getenv("RATE_LIMIT_PER_MIN", "120"))
        except ValueError:
            limit = 120
        client_ip = request.client.host if request.client else "unknown"
        if not store.check_rate_limit(client_ip, limit):
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Vượt quá giới hạn tần suất gọi API (Rate Limit). Vui lòng thử lại sau."
                },
                headers={
                    "X-Request-ID": request_id,
                    "X-Process-Time-Ms": str(elapsed_ms),
                },
            )

    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
    return response

_CREDIT_ONLY_SUMMARY_FIELDS = {
    "nhom_no_cic",
    "no_qua_han",
    "han_muc_chua_dung_vnd",
    "loai_tsbd",
    "gia_tri_tsbd_vnd",
    "missing_docs_count",
}


def _require_case(sme_id: str) -> None:
    if not case_exists(sme_id):
        raise HTTPException(
            status_code=404,
            detail=f"Không tìm thấy hồ sơ '{sme_id}'. Các mã demo chuẩn: {', '.join(DEMO_ORDER)}.",
        )


def _build_default_ml_signals(
    sme_id: str, cf: dict[str, Any], wc: dict[str, Any]
) -> MLSignals:
    if sme_id in DEMO_CASE_SPECS:
        return DEMO_CASE_SPECS[sme_id]["ml_signals"]
    runway = float(wc.get("cash_runway_months", 1.0))
    tier = "HIGH" if cf.get("persistent_gap_flag") or runway < 0.8 else ("MEDIUM" if runway < 1.3 else "LOW")
    score = 0.75 if tier == "HIGH" else (0.45 if tier == "MEDIUM" else 0.2)
    return MLSignals(
        model_status="contract_mock",
        seasonal_overlay=SeasonalOverlaySignal(
            hidden_gap_detected=bool(cf.get("lumpy_spike_weeks")),
            hidden_gap_weeks=list(cf.get("lumpy_spike_weeks", []))[:5],
            peak_to_trough_drop_pct=-14.8,
            summary_vi="Tín hiệu mùa vụ dự phòng trước khi gắn mô hình Local ML (Ngày 4).",
        ),
        alt_credit_risk=AltCreditRiskSignal(
            risk_score=score,
            risk_tier=tier,
            priority_rank_pct=round((1.0 - score) * 100.0, 1),
            uses_cic_or_bctc=False,
            top_shap_factors=[],
        ),
        anomaly_detector=AnomalySignal(
            is_anomaly=bool(cf.get("persistent_gap_flag")),
            anomaly_score=score,
            flags=["PERSISTENT_GAP"] if cf.get("persistent_gap_flag") else [],
            summary_vi="Đang dùng bộ lọc định lượng lõi; mô hình Isolation Forest sẽ gắn ở Ngày 4.",
        ),
    )


def _to_gap_metrics(cf: dict[str, Any]) -> GapMetrics:
    return GapMetrics(
        safety_buffer_vnd=cf["safety_buffer_vnd"],
        min_26w_bal_vnd=cf["min_26w_bal_vnd"],
        min_26w_week=cf["min_26w_week"],
        first_neg_week=cf["first_neg_week"],
        first_below_buffer_week=cf["first_below_buffer_week"],
        factual_deficit_26w_vnd=cf["factual_deficit_26w_vnd"],
        need_with_buffer_26w_vnd=cf["need_with_buffer_26w_vnd"],
        recovery_week=cf["recovery_week"],
        persistent_gap_flag=cf["persistent_gap_flag"],
    )


def _to_weekly_points(points: list[dict[str, Any]]) -> list[WeeklyCashflowPoint]:
    return [
        WeeklyCashflowPoint(
            tuan=p["tuan"],
            thu_ky_vong_vnd=p["thu_ky_vong_vnd"],
            chi_ky_vong_vnd=p["chi_ky_vong_vnd"],
            so_du_cuoi_vnd=p["so_du_cuoi_vnd"],
            safety_buffer_vnd=p["safety_buffer_vnd"],
            ml_seasonal_overlay_vnd=p["ml_seasonal_overlay_vnd"],
            cfar_p50_vnd=p["cfar_p50_vnd"],
            cfar_p90_vnd=p["cfar_p90_vnd"],
            cfar_p95_vnd=p["cfar_p95_vnd"],
        )
        for p in points
    ]


def _evaluate_case_live(sme_id: str) -> dict[str, Any]:
    _require_case(sme_id)
    bundle = load_case_bundle(sme_id)
    case = bundle["case"]
    cf = compute_cashflow_26w(
        opening_balance_vnd=int(case["tien_kha_dung_vnd"]),
        weekly_rows=bundle["weekly_rows"],
        opex_month_vnd=int(case["chi_phi_van_hanh_thang_vnd"]),
        sme_id=sme_id,
        reference_date=str(case["reference_date"]),
        critical_payment_date=str(case.get("ngay_chi_trong_yeu") or ""),
        with_cfar=True,
    )
    wc = compute_working_capital_metrics(
        case,
        bundle["ar_rows"],
        bundle["ap_rows"],
        bundle.get("bank_inflows_12m_vnd"),
    )
    dec_res = evaluate_decision(bundle, cf, wc, load_products())
    gap = _to_gap_metrics(cf)
    cashflow_pts = _to_weekly_points(cf["points"])
    ml_signals = _build_default_ml_signals(sme_id, cf, wc)
    return {
        "bundle": bundle,
        "summary": dict(case),
        "cf": cf,
        "wc": wc,
        "gap": gap,
        "cashflow_26w": cashflow_pts,
        "decision": dec_res["decision"],
        "dec_res": dec_res,
        "ml_signals": ml_signals,
        "demo_label": DEMO_CASE_SPECS[sme_id]["demo_label"] if sme_id in DEMO_CASE_SPECS else "",
    }


def _enforce_sme_actor_isolation(
    sme_id: str, role: RoleEnum | None, x_actor_sme_id: str | None
) -> None:
    """Prevent SME cross-tenant IDOR access (NFR #1 & VPBank Red Line #4)."""
    if not x_actor_sme_id:
        return
    if role is not None and role != RoleEnum.SME:
        return
    normalized_actor = x_actor_sme_id.strip()
    if normalized_actor and normalized_actor.upper() != sme_id.upper():
        store.append_audit(
            sme_id,
            normalized_actor,
            "IDOR_CROSS_TENANT_BLOCKED",
            {"requested_sme_id": sme_id},
        )
        raise HTTPException(
            status_code=403,
            detail=(
                "Từ chối truy cập chéo hồ sơ (IDOR / Red Line #4): "
                "không được dùng hoặc xem dữ liệu của doanh nghiệp khác."
            ),
        )


@app.get("/api/v1/health", response_model=HealthResponse, tags=["System"])
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        version="0.2.0-core-live",
        contract_mode="hybrid_live",
        sqlite_available=sqlite_available(),
        demo_cases=list(DEMO_ORDER),
    )


@app.get("/api/v1/cases", response_model=CaseListResponse, tags=["Cases"])
def list_cases(only_demo: Annotated[bool, Query()] = True) -> CaseListResponse:
    items: list[CaseListItem] = []
    for sme_id in list_case_ids(only_demo=only_demo, limit=50):
        live = _evaluate_case_live(sme_id)
        summary = live["summary"]
        gov = store.build_governance(sme_id)
        items.append(
            CaseListItem(
                sme_id=sme_id,
                display_name=summary["ten_doanh_nghiep"],
                loai_hinh=summary["loai_hinh"],
                nganh=summary["nganh"],
                pham_vi_tu_van=summary["pham_vi_tu_van"],
                is_demo_case=sme_id in DEMO_ORDER,
                demo_label=live["demo_label"],
                need_with_buffer_26w_vnd=live["gap"].need_with_buffer_26w_vnd,
                review_status=gov.review_status,
                advice_visible=gov.advice_visible,
            )
        )
    return CaseListResponse(total=len(items), cases=items)


@app.get("/api/v1/cases/{sme_id}/analyze", response_model=AnalyzeResponse, tags=["Analysis"])
def analyze_case(
    sme_id: str,
    role: Annotated[RoleEnum, Query()] = RoleEnum.RM,
    scenario_id: Annotated[str | None, Query()] = None,
    x_actor_sme_id: Annotated[str | None, Header(alias="X-Actor-SME-ID")] = None,
) -> AnalyzeResponse:
    live = _evaluate_case_live(sme_id)
    _enforce_sme_actor_isolation(sme_id, role, x_actor_sme_id)
    gov = store.build_governance(sme_id, scenario_id=scenario_id)
    cashflow = live["cashflow_26w"]
    gap = live["gap"]
    ml_signals = live["ml_signals"]
    summary = dict(live["summary"])
    missing_notices = build_missing_data_notices(summary, gov, role)

    # B5 Hard Pre-Approval Firewall when SME views before Checker approval
    pre_approval_sme = role == RoleEnum.SME and not gov.advice_visible
    if pre_approval_sme:
        for k in _CREDIT_ONLY_SUMMARY_FIELDS:
            summary.pop(k, None)
        decision = None
        trace: dict[str, Any] = {
            "pre_approval_locked": True,
            "advice_visible": False,
            "formula": "B(k) = opening + thu - chi; safety_buffer = max(round((14/30)*opex_month), 30M)",
            "lumpy_spike_weeks": live["cf"]["lumpy_spike_weeks"],
        }
    else:
        raw_decision = live["decision"]
        decision = mask_sme_decision(raw_decision) if role == RoleEnum.SME else raw_decision
        dec_res = live["dec_res"]
        trace = {
            "pre_approval_locked": False,
            "advice_visible": gov.advice_visible,
            "benefit": {
                "estimated_interest_cost_vnd": decision.blended_plan.estimated_interest_cost_vnd,
                "need_with_buffer_26w_vnd": gap.need_with_buffer_26w_vnd,
                "net_benefit_vnd": dec_res["net_benefit_vnd"],
            },
            "days_of_use": dec_res["days_of_use"],
            "repayment_date": dec_res["repayment_date"],
            "wc_metrics": live["wc"],
            "lumpy_spike_weeks": live["cf"]["lumpy_spike_weeks"],
            "non_credit_levers": dec_res["non_credit_levers"],
            "if_borrowed": dec_res["if_borrowed"],
            "rules_applied": ["R-01..R-25", "R-18", "R-19", "R-19b"],
            "methodology": get_methodology_metadata(),
        }

    return AnalyzeResponse(
        sme_id=sme_id,
        role=role,
        case_summary=summary,
        cashflow_26w=cashflow,
        gap_metrics=gap,
        ml_signals=ml_signals,
        decision=decision,
        missing_data_notices=missing_notices,
        trace=trace,
        governance=gov,
    )


@app.post("/api/v1/cases/{sme_id}/consent", response_model=ReviewStateResponse, tags=["Governance"])
def update_consent(
    sme_id: str,
    payload: ConsentUpdateRequest,
    x_actor_sme_id: Annotated[str | None, Header(alias="X-Actor-SME-ID")] = None,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ReviewStateResponse:
    _require_case(sme_id)
    _enforce_sme_actor_isolation(sme_id, None, x_actor_sme_id)
    payload_hash = hash_request_payload(payload.model_dump())
    if idempotency_key:
        status, cached = store.get_idempotent_response("consent", sme_id, idempotency_key, payload_hash)
        if status == "hit" and cached is not None:
            return ReviewStateResponse.model_validate(cached)
        if status == "conflict":
            raise HTTPException(
                status_code=409,
                detail="Idempotency-Key đã được dùng với nội dung yêu cầu khác.",
            )

    gov = store.set_consent(
        sme_id=sme_id,
        consent_type=payload.consent_type,
        granted=payload.granted,
        actor_id=payload.actor_id,
        note=payload.note,
    )
    msg = (
        f"Đã cấp quyền '{payload.consent_type.value}'."
        if payload.granted
        else f"Đã rút lại quyền '{payload.consent_type.value}' (Monotonic Re-Masking đã khóa hiển thị tư vấn)."
    )
    resp = ReviewStateResponse(sme_id=sme_id, governance=gov, message_vi=msg)
    if idempotency_key:
        store.save_idempotent_response("consent", sme_id, idempotency_key, payload_hash, resp.model_dump())
    return resp


@app.post("/api/v1/cases/{sme_id}/what-if", response_model=WhatIfResponse, tags=["Simulation"])
def simulate_what_if(sme_id: str, payload: WhatIfRequest) -> WhatIfResponse:
    live = _evaluate_case_live(sme_id)
    base_gap = live["gap"]
    base_rec = live["decision"].recommendation_type

    adj_cf = simulate_what_if_cashflow(
        live["bundle"],
        ar_delay_weeks=payload.ar_delay_weeks,
        revenue_shock_pct=payload.revenue_shock_pct,
        supplier_extension_days=payload.supplier_extension_days,
        owner_equity_vnd=payload.owner_equity_vnd,
    )
    adj_dec_res = evaluate_decision(live["bundle"], adj_cf, live["wc"], load_products())
    adjusted_need = int(adj_cf["need_with_buffer_26w_vnd"])
    adjusted_rec = adj_dec_res["decision"].recommendation_type
    adjusted_curve = _to_weekly_points(adj_cf["points"])

    scenario_body = payload.model_dump()
    scenario_fp = hashlib.sha256(
        json.dumps({"sme_id": sme_id, **scenario_body}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    scenario_id = f"SCN-{sme_id}-{scenario_fp[:8]}"

    case_state = store.get_case(sme_id)
    case_state.scenarios[scenario_id] = {
        "scenario_id": scenario_id,
        "adjustments": scenario_body,
        "adjusted_need_vnd": adjusted_need,
        "adjusted_recommendation": adjusted_rec.value,
        "scenario_fingerprint_sha256": scenario_fp,
    }
    store.append_audit(
        sme_id,
        "rm_simulator",
        "WHAT_IF_SIMULATED",
        {"scenario_id": scenario_id, "adjusted_need_vnd": adjusted_need, "adjusted_rec": adjusted_rec.value},
    )

    return WhatIfResponse(
        sme_id=sme_id,
        scenario_id=scenario_id,
        scenario_fingerprint_sha256=scenario_fp,
        adjustments=payload,
        base_need_vnd=base_gap.need_with_buffer_26w_vnd,
        adjusted_need_vnd=adjusted_need,
        base_recommendation=base_rec,
        adjusted_recommendation=adjusted_rec,
        cashflow_26w=adjusted_curve,
        summary_vi=(
            f"Kịch bản {scenario_id}: Nhu cầu vốn điều chỉnh từ {base_gap.need_with_buffer_26w_vnd:,} VND "
            f"thành {adjusted_need:,} VND ({adjusted_rec.value})."
        ),
    )


@app.post("/api/v1/cases/{sme_id}/call-note", response_model=CallNoteParseResponse, tags=["AI Advisory"])
def parse_call_note(sme_id: str, payload: CallNoteParseRequest) -> CallNoteParseResponse:
    _require_case(sme_id)
    masked_note, redactions = mask_pii_first(payload.raw_note)

    ar_delay = 0
    m_delay = re.search(r"(?:trễ|chậm|lùi|\+)\s*(\d+)\s*tuần", masked_note, re.IGNORECASE)
    if m_delay:
        ar_delay = min(12, int(m_delay.group(1)))

    sup_days = 0
    m_sup = re.search(r"gia\s*hạn\s*(\d+)\s*ngày", masked_note, re.IGNORECASE)
    if m_sup:
        sup_days = min(90, int(m_sup.group(1)))

    equity_vnd = 0
    m_eq = re.search(r"góp\s*vốn\s*(\d+(?:[.,]\d+)?)\s*(tỷ|triệu)", masked_note, re.IGNORECASE)
    if m_eq:
        val = float(m_eq.group(1).replace(",", "."))
        unit = m_eq.group(2).lower()
        equity_vnd = int(val * (1_000_000_000 if unit == "tỷ" else 1_000_000))

    req = WhatIfRequest(
        ar_delay_weeks=ar_delay,
        supplier_extension_days=sup_days,
        owner_equity_vnd=equity_vnd,
        note=masked_note,
    )
    sim = simulate_what_if(sme_id, req)
    warnings = []
    if redactions > 0:
        warnings.append(f"Đã tự động che {redactions} trường PII trước khi trích xuất.")

    store.append_audit(
        sme_id,
        payload.actor_id,
        "CALL_NOTE_PARSED",
        {"suggested_scenario_id": sim.scenario_id, "pii_redactions": redactions},
    )
    return CallNoteParseResponse(
        sme_id=sme_id,
        pii_masked_note=masked_note,
        extracted_adjustments=req,
        suggested_scenario_id=sim.scenario_id,
        warnings=warnings,
    )


@app.post("/api/v1/cases/{sme_id}/chat", response_model=ChatResponse, tags=["AI Advisory"])
def chat_with_agent(
    sme_id: str,
    payload: ChatRequest,
    x_actor_sme_id: Annotated[str | None, Header(alias="X-Actor-SME-ID")] = None,
) -> ChatResponse:
    live = _evaluate_case_live(sme_id)
    _enforce_sme_actor_isolation(sme_id, payload.role, x_actor_sme_id)
    gov = store.build_governance(sme_id, scenario_id=payload.scenario_id)

    # B5 Mandatory Ordering: PII-First Masking -> Multi-Turn History Injection Scan
    masked_msg, redactions = mask_pii_first(payload.message)
    masked_history: list[str] = []
    for turn in payload.history:
        m_turn, turn_red = mask_pii_first(turn.content)
        redactions += turn_red
        masked_history.append(m_turn)

    pre_approval_sme = payload.role == RoleEnum.SME and not gov.advice_visible

    if scan_multi_turn_injection(masked_msg, masked_history):
        store.append_audit(
            sme_id,
            payload.role.value,
            "AI_CHAT_REFUSED_INJECTION",
            {"pii_redactions": redactions},
        )
        return ChatResponse(
            sme_id=sme_id,
            reply=(
                "Yêu cầu bị từ chối bởi cổng bảo mật: phát hiện dấu hiệu ghi đè chỉ thị hệ thống "
                "trong hội thoại. Vui lòng đặt câu hỏi về dòng tiền hoặc điều kiện tài trợ hợp lệ."
            ),
            citations=[],
            guardrails=GuardrailReport(
                pii_masked=True,
                pii_redactions=redactions,
                injection_blocked=True,
                multi_turn_scanned=True,
                hypothetical_quarantined=True,
                numbers_verified=True,
                pre_approval_firewall_applied=pre_approval_sme,
                provider_used="contract_mock",
            ),
            used_tools=[],
        )

    # VPBank Red Line #4: Block cross-SME references inside single-tenant chat
    foreign_smes = scan_cross_sme_leakage(sme_id, masked_msg, masked_history)
    if foreign_smes:
        store.append_audit(
            sme_id,
            payload.role.value,
            "AI_CHAT_REFUSED_CROSS_TENANT",
            {"foreign_sme_ids": foreign_smes, "pii_redactions": redactions},
        )
        return ChatResponse(
            sme_id=sme_id,
            reply=(
                f"Từ chối theo nguyên tắc cô lập dữ liệu (VPBank Red Line #4): không được dùng hoặc "
                f"truy vấn dữ liệu của hồ sơ khác ({', '.join(foreign_smes)}) trong phiên làm việc {sme_id}."
            ),
            citations=[],
            guardrails=GuardrailReport(
                pii_masked=True,
                pii_redactions=redactions,
                injection_blocked=False,
                multi_turn_scanned=True,
                hypothetical_quarantined=True,
                numbers_verified=True,
                pre_approval_firewall_applied=pre_approval_sme,
                cross_tenant_blocked=True,
                provider_used="contract_mock",
            ),
            used_tools=[],
        )

    # VPBank Slide 08 & Q9: Disclose missing SoR data honestly + log for distillation
    missing_reason = detect_missing_data_or_rate_guarantee_query(masked_msg)
    if missing_reason:
        store.append_audit(
            sme_id,
            payload.role.value,
            "AI_QUERY_UNANSWERED_LOGGED",
            {
                "reason": missing_reason,
                "pii_redactions": redactions,
                "masked_query_preview": masked_msg[:160],
            },
        )
        return ChatResponse(
            sme_id=sme_id,
            reply=(
                "Thiếu dữ liệu trên System of Record hoặc yêu cầu vượt thẩm quyền cam kết lãi suất; "
                "hệ thống không tự suy đoán số liệu và đã ghi nhận để RM/Knowledge Base xử lý."
            ),
            citations=[LEGAL_CORPUS_SAMPLE[0], LEGAL_CORPUS_SAMPLE[1]],
            guardrails=GuardrailReport(
                pii_masked=True,
                pii_redactions=redactions,
                injection_blocked=False,
                multi_turn_scanned=True,
                hypothetical_quarantined=True,
                numbers_verified=True,
                pre_approval_firewall_applied=pre_approval_sme,
                missing_data_disclosed=True,
                unanswered_logged=True,
                provider_used="contract_mock",
            ),
            used_tools=["log_unanswered_query"],
        )

    gap = live["gap"]
    if pre_approval_sme:
        raw_reply = (
            f"Hồ sơ {sme_id} đang ở trạng thái chờ thẩm định ({gov.review_status.value}). "
            f"Thâm hụt dòng tiền 26 tuần ghi nhận {gap.factual_deficit_26w_vnd:,} VND "
            f"tại tuần {gap.min_26w_week} (đệm an toàn {gap.safety_buffer_vnd:,} VND). "
            "Khuyến nghị sản phẩm tín dụng chi tiết sẽ chỉ hiển thị sau khi Credit Checker phê duyệt."
        )
        reply = sanitize_pre_approval_reply(raw_reply)
        citations = [LEGAL_CORPUS_SAMPLE[0], LEGAL_CORPUS_SAMPLE[3]]
        used_tools = ["get_cashflow_summary_pre_approval"]
        allowed_nums = collect_allowed_numbers(
            case_summary=live["summary"],
            gap_metrics=gap,
            cashflow_26w=live["cashflow_26w"],
        )
    else:
        decision = live["decision"]
        reply = (
            f"[{payload.persona.value}] {sme_id}: Nhu cầu vốn kèm đệm là "
            f"{gap.need_with_buffer_26w_vnd:,} VND tại tuần {gap.min_26w_week}. "
            f"Kết luận từ Engine: {decision.recommendation_type.value} — {decision.headline_vi} "
            "(Lưu ý: đây là tư vấn hỗ trợ thẩm định, không phải quyết định phê duyệt tín dụng)."
        )
        citations = LEGAL_CORPUS_SAMPLE[:3]
        used_tools = ["get_cashflow_summary", "get_product_recommendation", "query_legal_rag"]
        allowed_nums = collect_allowed_numbers(
            case_summary=live["summary"],
            gap_metrics=gap,
            decision=decision,
            cashflow_26w=live["cashflow_26w"],
            wc_metrics=live["wc"],
            trace=live["dec_res"],
        )

    numbers_ok, unverified_tokens = verify_numbers(reply, allowed_nums)

    store.append_audit(
        sme_id,
        payload.role.value,
        "AI_CHAT_ANSWERED",
        {
            "persona": payload.persona.value,
            "pre_approval_firewall_applied": pre_approval_sme,
            "pii_redactions": redactions,
            "numbers_verified": numbers_ok,
            "unverified_tokens": unverified_tokens,
            "used_tools": used_tools,
        },
    )

    return ChatResponse(
        sme_id=sme_id,
        reply=reply,
        citations=citations,
        guardrails=GuardrailReport(
            pii_masked=True,
            pii_redactions=redactions,
            injection_blocked=False,
            multi_turn_scanned=True,
            hypothetical_quarantined=True,
            numbers_verified=numbers_ok,
            pre_approval_firewall_applied=pre_approval_sme,
            provider_used="contract_mock",
        ),
        used_tools=used_tools,
    )


@app.post("/api/v1/cases/{sme_id}/review/submit", response_model=ReviewStateResponse, tags=["Governance"])
def submit_for_review(
    sme_id: str,
    payload: SubmitReviewRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ReviewStateResponse:
    _require_case(sme_id)
    payload_hash = hash_request_payload(payload.model_dump())
    if idempotency_key:
        status, cached = store.get_idempotent_response(
            "review_submit", sme_id, idempotency_key, payload_hash
        )
        if status == "hit" and cached is not None:
            return ReviewStateResponse.model_validate(cached)
        if status == "conflict":
            raise HTTPException(
                status_code=409,
                detail="Idempotency-Key đã được dùng với nội dung yêu cầu khác.",
            )

    case_state = store.get_case(sme_id)

    # Gate C1 + Customer Data Consent mandatory before submission
    if not (case_state.consent.customer_data and case_state.consent.cic_app_c1):
        raise HTTPException(
            status_code=409,
            detail="Thiếu đồng ý khách hàng (customer_data và cic_app_c1) — không thể trình duyệt.",
        )

    if payload.scenario_id and payload.scenario_id not in case_state.scenarios:
        raise HTTPException(
            status_code=404,
            detail=f"Không tìm thấy kịch bản What-If '{payload.scenario_id}' để đóng băng (B3).",
        )

    # B5 Server-Side Narrative Verification
    violations = find_approval_violations(payload.narrative)
    if violations:
        raise HTTPException(
            status_code=422,
            detail="Narrative vi phạm tường bảo mật tiền phê duyệt (chứa ngôn ngữ khẳng định duyệt vay).",
        )

    # B2 Superseded Re-Masking: submitting a new revision immediately hides old approval
    if case_state.frozen_fingerprint_sha256 is not None:
        case_state.revision += 1
    case_state.advice_visible = False
    case_state.review_status = ReviewStatusEnum.PENDING_REVIEW
    case_state.maker_id = payload.maker_id
    case_state.checker_id = None
    case_state.pinned_scenario_id = payload.scenario_id
    case_state.frozen_fingerprint_sha256 = store.current_fingerprint(
        sme_id, scenario_id=payload.scenario_id
    )

    store.append_audit(
        sme_id,
        payload.maker_id,
        "REVIEW_SUBMITTED",
        {
            "revision": case_state.revision,
            "scenario_id": payload.scenario_id,
            "frozen_fingerprint_sha256": case_state.frozen_fingerprint_sha256,
            "prompt_hash": payload.prompt_hash,
        },
    )
    gov = store.build_governance(sme_id)
    resp = ReviewStateResponse(
        sme_id=sme_id,
        governance=gov,
        message_vi=f"Đã trình duyệt vòng {case_state.revision} (advice_visible=False tới khi Checker duyệt).",
    )
    if idempotency_key:
        store.save_idempotent_response(
            "review_submit", sme_id, idempotency_key, payload_hash, resp.model_dump()
        )
    return resp


@app.post("/api/v1/cases/{sme_id}/review/decide", response_model=ReviewStateResponse, tags=["Governance"])
def decide_review(
    sme_id: str,
    payload: ReviewDecisionRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ReviewStateResponse:
    _require_case(sme_id)
    payload_hash = hash_request_payload(payload.model_dump())
    if idempotency_key:
        status, cached = store.get_idempotent_response(
            "review_decide", sme_id, idempotency_key, payload_hash
        )
        if status == "hit" and cached is not None:
            return ReviewStateResponse.model_validate(cached)
        if status == "conflict":
            raise HTTPException(
                status_code=409,
                detail="Idempotency-Key đã được dùng với nội dung yêu cầu khác.",
            )

    case_state = store.get_case(sme_id)

    if case_state.review_status != ReviewStatusEnum.PENDING_REVIEW:
        raise HTTPException(
            status_code=409,
            detail=f"Hồ sơ đang ở trạng thái {case_state.review_status.value}, chưa sẵn sàng để Checker quyết định.",
        )

    # Maker != Checker segregation of duties (Law 32/2024 Art. 101)
    if case_state.maker_id and payload.checker_id == case_state.maker_id:
        raise HTTPException(
            status_code=403,
            detail="Vi phạm nguyên tắc 4 mắt: Checker không được trùng với Maker.",
        )

    gov_now = store.build_governance(sme_id)

    # B2 Pre-Decision Blocking Lock (HTTP 409)
    if payload.action == "APPROVE":
        if (
            payload.expected_fingerprint_sha256
            and payload.expected_fingerprint_sha256 != case_state.frozen_fingerprint_sha256
        ):
            raise HTTPException(
                status_code=409,
                detail="Pre-Decision Blocking Lock: input_fingerprint đã thay đổi so với snapshot trình duyệt.",
            )
        if not gov_now.fingerprint_matches:
            raise HTTPException(
                status_code=409,
                detail="Pre-Decision Blocking Lock: fingerprint_matches = False.",
            )
        if not gov_now.sla_deadline_ok and not payload.override_sla_confirmed:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Pre-Decision Blocking Lock (SLA): thời gian giải ngân ({gov_now.disbursement_days} ngày) "
                    f"vượt quá hạn chi ({gov_now.days_until_need_date} ngày). Cần override_sla_confirmed=true."
                ),
            )

        case_state.review_status = ReviewStatusEnum.APPROVED
        case_state.advice_visible = True
        msg = "Đã phê duyệt hồ sơ (advice_visible=True)."
    elif payload.action == "REJECT":
        case_state.review_status = ReviewStatusEnum.REJECTED
        case_state.advice_visible = False
        msg = "Đã từ chối hồ sơ (Monotonic Re-Masking: advice_visible=False)."
    else:
        case_state.review_status = ReviewStatusEnum.CHANGES_REQUESTED
        case_state.advice_visible = False
        msg = "Yêu cầu bổ sung hồ sơ (Monotonic Re-Masking: advice_visible=False)."

    case_state.checker_id = payload.checker_id
    store.append_audit(
        sme_id,
        payload.checker_id,
        f"REVIEW_{payload.action}",
        {
            "revision": case_state.revision,
            "advice_visible": case_state.advice_visible,
            "comment": payload.comment,
        },
    )
    gov = store.build_governance(sme_id)
    resp = ReviewStateResponse(sme_id=sme_id, governance=gov, message_vi=msg)
    if idempotency_key:
        store.save_idempotent_response(
            "review_decide", sme_id, idempotency_key, payload_hash, resp.model_dump()
        )
    return resp


@app.get("/api/v1/cases/{sme_id}/audit", response_model=AuditLogResponse, tags=["Governance"])
def get_audit_log(sme_id: str) -> AuditLogResponse:
    _require_case(sme_id)
    case_state = store.get_case(sme_id)
    return AuditLogResponse(
        sme_id=sme_id,
        chain_valid=store.verify_chain(sme_id),
        entries=list(case_state.audit_entries),
    )


@app.get("/api/v1/cases/{sme_id}/report", response_model=ReportResponse, tags=["Reports"])
def get_printable_report(
    sme_id: str,
    role: Annotated[RoleEnum, Query()] = RoleEnum.RM,
    x_actor_sme_id: Annotated[str | None, Header(alias="X-Actor-SME-ID")] = None,
) -> ReportResponse:
    live = _evaluate_case_live(sme_id)
    _enforce_sme_actor_isolation(sme_id, role, x_actor_sme_id)
    gov = store.build_governance(sme_id)
    if role == RoleEnum.SME and not gov.advice_visible:
        raise HTTPException(
            status_code=403,
            detail="Báo cáo tư vấn bị khóa cho tới khi Credit Checker phê duyệt và còn hiệu lực consent.",
        )

    raw_decision = live["decision"]
    decision = mask_sme_decision(raw_decision) if role == RoleEnum.SME else raw_decision
    return ReportResponse(
        sme_id=sme_id,
        role=role,
        generated_at=utc_now_iso(),
        review_status=gov.review_status,
        pinned_scenario_id=gov.pinned_scenario_id,
        input_fingerprint_sha256=gov.input_fingerprint_sha256,
        case_summary=dict(live["summary"]),
        gap_metrics=live["gap"],
        decision=decision,
        ml_signals=live["ml_signals"],
        citations=LEGAL_CORPUS_SAMPLE,
    )
