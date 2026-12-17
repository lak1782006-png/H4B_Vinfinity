"""FastAPI entry point and v1 API Contract for CashCompass (Team VINfinity)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import unicodedata
import uuid
from datetime import date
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
    evaluate_case_core,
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
from src.core.cashflow import compute_working_capital_metrics, simulate_what_if_cashflow
from src.core.data_loader import (
    DEMO_ORDER,
    case_exists,
    list_case_ids,
    load_products,
    sqlite_available,
)
from src.core.governance import (
    _parse_numeric_token,
    _strip_zero_width,
    collect_allowed_numbers,
    verify_numbers,
)
from src.core.params import REFERENCE_DATE_DEFAULT, get_methodology_metadata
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


def _normalize_actor_id(raw: str, *, field_name: str = "actor_id") -> str:
    cleaned = _strip_zero_width(unicodedata.normalize("NFKC", raw)).strip()
    norm = cleaned.casefold()
    if not norm:
        raise HTTPException(
            status_code=422,
            detail=f"{field_name} không được để trống hoặc chỉ chứa ký tự vô hình.",
        )
    return norm


def _build_default_ml_signals(
    sme_id: str,
    cf: dict[str, Any],
    wc: dict[str, Any],
    case: dict[str, Any] | None = None,
) -> MLSignals:
    """Build D-13 Cold-Start ML signals (BRD v2.9 §9.3C compliant: no fake SHAP, no future leakage)."""
    _ = (sme_id, cf)
    runway = float(wc.get("cash_runway_months") or 0.0)
    dq06_ok = wc.get("dq06_passed")
    has_einv = bool(int((case or {}).get("co_hoa_don_dien_tu") or 0))
    is_hkd = (case or {}).get("loai_hinh") == "Hộ kinh doanh"

    # Block 3.2 Cold-Start: Transparent expert-weight Cashflow Health Score (0-100, NOT PD)
    score_runway = min(40.0, max(0.0, runway / 2.0 * 40.0))
    score_dq06 = 30.0 if dq06_ok is True else (15.0 if dq06_ok is None else 8.0)
    score_einv = 20.0 if has_einv else 5.0
    ar_overdue = int((case or {}).get("ar_overdue_vnd") or 0)
    score_stability = 10.0 if ar_overdue == 0 else 4.0
    health_score = round(score_runway + score_dq06 + score_einv + score_stability, 1)
    risk_score = round(max(0.0, min(1.0, 1.0 - health_score / 100.0)), 2)
    tier = "LOW" if health_score >= 70.0 else ("MEDIUM" if health_score >= 45.0 else "HIGH")

    hkd_note = (
        " (HKD không có BCTC: dùng dòng tiền tài khoản/DQ06 & HĐĐT; chưa quy ra PD)"
        if is_hkd
        else " (chỉ số sức khỏe dòng tiền tham khảo, chưa quy ra PD)"
    )
    return MLSignals(
        model_status="cold_start_baseline",
        lifecycle_mode="cold_start",
        gate_reason_vi=(
            "Chế độ Cold-Start (D-13 / BRD §9.3C): dữ liệu 12 tháng chưa đủ chu kỳ ≥24 tháng "
            "và chưa có nhãn vỡ nợ quan sát độc lập; không dùng nhãn từ engine hay dữ liệu tương lai."
        ),
        seasonal_overlay=SeasonalOverlaySignal(
            status="cold_start",
            hidden_gap_detected=False,
            hidden_gap_weeks=[],
            peak_to_trough_drop_pct=0.0,
            summary_vi=(
                "Chế độ Cold-Start (<24 tháng): giữ nguyên B(k) gốc (không vẽ đè); "
                "dùng nút Preset What-If mùa vụ ngành để thử độ nhạy."
            ),
        ),
        alt_credit_risk=AltCreditRiskSignal(
            status="cold_start",
            risk_score=risk_score,
            risk_tier=tier,
            cashflow_health_score=health_score,
            priority_rank_pct=None,
            uses_cic_or_bctc=False,
            top_shap_factors=[],
        ),
        anomaly_detector=AnomalySignal(
            status="not_deployed",
            is_anomaly=None,
            anomaly_score=None,
            flags=[],
            summary_vi=(
                f"Cashflow Health Score: {health_score}/100{hkd_note}. "
                "Bộ lọc bất thường sao kê quá khứ chưa triển khai trong bản Cold-Start "
                "(đang chờ PO chốt O-11: Isolation Forest hoặc median/MAD)."
            ),
        ),
    )


def _to_gap_metrics(cf: dict[str, Any]) -> GapMetrics:
    return GapMetrics(
        safety_buffer_vnd=cf["safety_buffer_vnd"],
        min_26w_bal_vnd=cf["min_26w_bal_vnd"],
        min_26w_week=cf["min_26w_week"],
        first_neg_week=cf["first_neg_week"],
        first_below_buffer_week=cf["first_below_buffer_week"],
        first_restoration_week=cf.get("first_restoration_week"),
        recurrence_flag=bool(cf.get("recurrence_flag", False)),
        factual_deficit_26w_vnd=cf["factual_deficit_26w_vnd"],
        need_with_buffer_26w_vnd=cf["need_with_buffer_26w_vnd"],
        recovery_week=cf["recovery_week"],
        persistent_gap_flag=cf["persistent_gap_flag"],
        need_date=cf.get("need_date"),
        days_until_need_date=cf.get("days_until_need_date"),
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


def _evaluate_case_live(
    sme_id: str,
    scenario_id: str | None = None,
    *,
    use_pinned: bool = True,
) -> dict[str, Any]:
    _require_case(sme_id)
    with store.lock:
        case_state = store.get_case(sme_id)
        if scenario_id is not None:
            if scenario_id not in case_state.scenarios:
                raise HTTPException(
                    status_code=404,
                    detail=f"Không tìm thấy kịch bản What-If '{scenario_id}'.",
                )
            scenario_payload = case_state.scenarios[scenario_id]
        elif use_pinned and case_state.pinned_scenario_id:
            scenario_payload = case_state.scenarios.get(case_state.pinned_scenario_id)
        else:
            scenario_payload = None
    eval_res = evaluate_case_core(
        sme_id, scenario_payload=scenario_payload, with_cfar=True
    )
    cf = eval_res["cf"]
    wc = eval_res["wc"]
    dec_res = eval_res["dec_res"]
    gap = _to_gap_metrics(cf)
    cashflow_pts = _to_weekly_points(cf["points"])
    ml_signals = _build_default_ml_signals(sme_id, cf, wc, eval_res["case"])
    return {
        "bundle": eval_res["bundle"],
        "summary": dict(eval_res["case"]),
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
    """Prevent SME cross-tenant IDOR access unconditionally whenever header is sent."""
    if x_actor_sme_id is None:
        return
    normalized_actor = _strip_zero_width(x_actor_sme_id).strip()
    if not normalized_actor or normalized_actor.upper() != sme_id.upper():
        store.append_audit(
            sme_id,
            normalized_actor or "blank_actor_header",
            "IDOR_CROSS_TENANT_BLOCKED",
            {"requested_sme_id": sme_id, "requested_role": role.value if role else None},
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
def list_cases(
    only_demo: Annotated[bool, Query()] = True,
    scope: Annotated[str | None, Query()] = None,
    decision: Annotated[str | None, Query()] = None,
    mask_names: Annotated[bool, Query()] = True,
    role: Annotated[RoleEnum, Query()] = RoleEnum.RM,
    x_actor_sme_id: Annotated[str | None, Header(alias="X-Actor-SME-ID")] = None,
) -> CaseListResponse:
    actor_filter = _strip_zero_width(x_actor_sme_id).strip().upper() if x_actor_sme_id else None
    effective_mask_names = True if role == RoleEnum.SME else mask_names
    positive_items: list[CaseListItem] = []
    zero_items: list[CaseListItem] = []
    for sme_id in list_case_ids(only_demo=only_demo, limit=50):
        if actor_filter and sme_id.upper() != actor_filter:
            continue
        live = _evaluate_case_live(sme_id)
        summary = live["summary"]
        rec_val = live["decision"].recommendation_type
        gov = store.build_governance(sme_id)
        visible_rec = None if (role == RoleEnum.SME and not gov.advice_visible) else rec_val
        if scope and summary["pham_vi_tu_van"] != scope:
            continue
        if decision and (visible_rec is None or visible_rec.value != decision):
            continue
        display_name = (
            f"{sme_id} · {summary['nganh']}"
            if effective_mask_names
            else summary["ten_doanh_nghiep"]
        )
        item = CaseListItem(
            sme_id=sme_id,
            display_name=display_name,
            loai_hinh=summary["loai_hinh"],
            nganh=summary["nganh"],
            pham_vi_tu_van=summary["pham_vi_tu_van"],
            is_demo_case=sme_id in DEMO_ORDER,
            demo_label=live["demo_label"],
            need_with_buffer_26w_vnd=live["gap"].need_with_buffer_26w_vnd,
            days_until_need_date=live["gap"].days_until_need_date,
            recommendation_type=visible_rec,
            review_status=gov.review_status,
            advice_visible=gov.advice_visible,
        )
        if item.need_with_buffer_26w_vnd > 0:
            positive_items.append(item)
        else:
            zero_items.append(item)

    positive_items.sort(
        key=lambda x: (
            x.days_until_need_date is None,
            x.days_until_need_date if x.days_until_need_date is not None else 999999,
            -x.need_with_buffer_26w_vnd,
            x.sme_id,
        )
    )
    items = [*positive_items, *zero_items]
    return CaseListResponse(total=len(items), cases=items)


@app.get("/api/v1/cases/{sme_id}/analyze", response_model=AnalyzeResponse, tags=["Analysis"])
def analyze_case(
    sme_id: str,
    role: Annotated[RoleEnum, Query()] = RoleEnum.RM,
    scenario_id: Annotated[str | None, Query()] = None,
    x_actor_sme_id: Annotated[str | None, Header(alias="X-Actor-SME-ID")] = None,
) -> AnalyzeResponse:
    _require_case(sme_id)
    _enforce_sme_actor_isolation(sme_id, role, x_actor_sme_id)
    live = _evaluate_case_live(sme_id, scenario_id=scenario_id)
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
            "formula": "B(k) = opening + thu - chi; safety_buffer = max(round_half_up_1000((14/30)*opex_month), 30M)",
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
    payload_hash = hash_request_payload(payload.model_dump(mode="json"))
    with store.lock:
        if idempotency_key:
            status, cached = store.get_idempotent_response(
                "consent", sme_id, idempotency_key, payload_hash
            )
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
            store.save_idempotent_response(
                "consent", sme_id, idempotency_key, payload_hash, resp.model_dump(mode="json")
            )
        return resp


@app.post("/api/v1/cases/{sme_id}/what-if", response_model=WhatIfResponse, tags=["Simulation"])
def simulate_what_if(
    sme_id: str,
    payload: WhatIfRequest,
    role: Annotated[RoleEnum, Query()] = RoleEnum.RM,
    x_actor_sme_id: Annotated[str | None, Header(alias="X-Actor-SME-ID")] = None,
) -> WhatIfResponse:
    _require_case(sme_id)
    _enforce_sme_actor_isolation(sme_id, role, x_actor_sme_id)
    if role == RoleEnum.SME and not store.build_governance(sme_id).advice_visible:
        raise HTTPException(
            status_code=403,
            detail="Khách hàng SME chưa được xem kết quả mô phỏng What-If trước khi phê duyệt.",
        )

    live = _evaluate_case_live(sme_id, use_pinned=False)
    base_gap = live["gap"]
    base_need = base_gap.need_with_buffer_26w_vnd
    base_rec = live["decision"].recommendation_type

    adj_cf = simulate_what_if_cashflow(
        live["bundle"],
        ar_delay_weeks=payload.ar_delay_weeks,
        revenue_shock_pct=payload.revenue_shock_pct,
        supplier_extension_days=payload.supplier_extension_days,
        owner_equity_vnd=payload.owner_equity_vnd,
        invoice_id=payload.invoice_id,
        bill_id=payload.bill_id,
    )
    if adj_cf.get("selector_error"):
        raise HTTPException(status_code=422, detail=str(adj_cf["selector_error"]))

    eff_bundle = {
        **live["bundle"],
        "ar_rows": adj_cf.get("adjusted_ar_rows", live["bundle"].get("ar_rows", [])),
        "ap_rows": adj_cf.get("adjusted_ap_rows", live["bundle"].get("ap_rows", [])),
    }
    eff_wc = compute_working_capital_metrics(
        eff_bundle["case"],
        eff_bundle["ar_rows"],
        eff_bundle["ap_rows"],
        eff_bundle.get("bank_inflows_12m_vnd"),
    )
    has_relief = payload.owner_equity_vnd > 0 or payload.supplier_extension_days > 0
    adjusted_need = int(adj_cf["need_with_buffer_26w_vnd"])
    adj_dec_res = evaluate_decision(
        eff_bundle,
        adj_cf,
        eff_wc,
        load_products(),
        confirmed_non_credit_relief=bool(has_relief and base_need > 0 and adjusted_need == 0),
        base_need_vnd=base_need,
    )
    adjusted_rec = adj_dec_res["decision"].recommendation_type
    adjusted_curve = _to_weekly_points(adj_cf["points"])

    masked_note, _ = mask_pii_first(payload.note)
    scenario_body = payload.model_dump(mode="json")
    scenario_body["note"] = masked_note
    scenario_fp = hashlib.sha256(
        json.dumps({"sme_id": sme_id, **scenario_body}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    scenario_id = f"SCN-{sme_id}-{scenario_fp[:8]}"

    with store.lock:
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
            {
                "scenario_id": scenario_id,
                "adjusted_need_vnd": adjusted_need,
                "adjusted_rec": adjusted_rec.value,
            },
        )

    return WhatIfResponse(
        sme_id=sme_id,
        scenario_id=scenario_id,
        scenario_fingerprint_sha256=scenario_fp,
        adjustments=payload,
        base_need_vnd=base_need,
        adjusted_need_vnd=adjusted_need,
        adjusted_need_date=adj_cf.get("need_date"),
        beyond_w26_inflows_vnd=int(adj_cf.get("beyond_w26_inflows_vnd", 0)),
        beyond_w26_liabilities=adj_cf.get("beyond_w26_liabilities", []),
        selector_warnings=list(adj_cf.get("selector_warnings", [])),
        base_recommendation=base_rec,
        adjusted_recommendation=adjusted_rec,
        cashflow_26w=adjusted_curve,
        summary_vi=(
            f"Kịch bản {scenario_id}: Nhu cầu vốn điều chỉnh từ {base_need:,} VND "
            f"thành {adjusted_need:,} VND ({adjusted_rec.value})."
        ),
    )


@app.post("/api/v1/cases/{sme_id}/call-note", response_model=CallNoteParseResponse, tags=["AI Advisory"])
def parse_call_note(
    sme_id: str,
    payload: CallNoteParseRequest,
    role: Annotated[RoleEnum, Query()] = RoleEnum.RM,
    x_actor_sme_id: Annotated[str | None, Header(alias="X-Actor-SME-ID")] = None,
) -> CallNoteParseResponse:
    _require_case(sme_id)
    _enforce_sme_actor_isolation(sme_id, role, x_actor_sme_id)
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
    warnings: list[str] = []
    if redactions > 0:
        warnings.append(f"Đã tự động che {redactions} trường PII trước khi trích xuất.")

    m_eq = re.search(
        r"góp\s*vốn\s*(-?\d+(?:[.,]\d{3})+|-?\d+(?:[.,]\d+)?)\s*(tỷ|triệu|tr)\b",
        masked_note,
        re.IGNORECASE,
    )
    if m_eq:
        raw_num_str = m_eq.group(1)
        if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", raw_num_str):
            raw_num_str = raw_num_str.replace(".", "")
        parsed_eq = _parse_numeric_token(raw_num_str, m_eq.group(2))
        if parsed_eq is not None and parsed_eq > 0:
            equity_vnd = round(parsed_eq)
    elif re.search(r"góp\s*vốn", masked_note, re.IGNORECASE):
        warnings.append("Phát hiện cụm 'góp vốn' nhưng không đọc được số tiền/đơn vị (tỷ/triệu/tr).")

    req = WhatIfRequest(
        ar_delay_weeks=ar_delay,
        supplier_extension_days=sup_days,
        owner_equity_vnd=equity_vnd,
        note=masked_note,
    )
    sim = simulate_what_if(sme_id, req, role=role, x_actor_sme_id=x_actor_sme_id)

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
    _require_case(sme_id)
    _enforce_sme_actor_isolation(sme_id, payload.role, x_actor_sme_id)
    live = _evaluate_case_live(sme_id, scenario_id=payload.scenario_id)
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
            wc_metrics=live["wc"],
            trace=live["dec_res"],
        )

    numbers_ok, unverified_tokens = verify_numbers(reply, allowed_nums)
    if not numbers_ok:
        # Fail-closed R-24 safety net: never deliver unverified quantitative text
        if pre_approval_sme:
            reply = (
                f"Hồ sơ {sme_id} đang chờ thẩm định ({gov.review_status.value}). "
                f"Thâm hụt dòng tiền 26 tuần tối đa ghi nhận {gap.factual_deficit_26w_vnd:,} VND "
                f"tại tuần {gap.min_26w_week}."
            )
        else:
            reply = (
                f"{sme_id}: Nhu cầu vốn kèm đệm là {gap.need_with_buffer_26w_vnd:,} VND "
                f"tại tuần {gap.min_26w_week} ({live['decision'].recommendation_type.value})."
            )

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
    maker_norm = _normalize_actor_id(payload.maker_id, field_name="maker_id")
    payload_hash = hash_request_payload(payload.model_dump(mode="json"))

    with store.lock:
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

        # B5 Server-Side Narrative Verification (approval language + AC-08-04a numeric consistency)
        violations = find_approval_violations(payload.narrative)
        if violations:
            raise HTTPException(
                status_code=422,
                detail="Narrative vi phạm tường bảo mật tiền phê duyệt (chứa ngôn ngữ khẳng định duyệt vay).",
            )
        target_eval = _evaluate_case_live(sme_id, scenario_id=payload.scenario_id)
        if target_eval["decision"].r19b_flag and not payload.r19b_a01_verified:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Cổng kiểm soát trước trình duyệt (R-19b / BRD §2.10): hồ sơ không phục hồi trên đệm trong 26 tuần; "
                    "RM bắt buộc xác nhận r19b_a01_verified=true (đối chiếu nguồn trả nợ A-01 / kỳ trả gốc) trước khi trình."
                ),
            )
        allowed_nums = collect_allowed_numbers(
            case_summary=target_eval["summary"],
            gap_metrics=target_eval["gap"],
            decision=target_eval["decision"],
            cashflow_26w=target_eval["cashflow_26w"],
            wc_metrics=target_eval["wc"],
            trace=target_eval["dec_res"],
        )
        nar_ok, bad_nar_tokens = verify_numbers(payload.narrative, allowed_nums)
        if not nar_ok:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Narrative chứa số liệu chưa khớp với đầu ra Engine của hồ sơ/kịch bản: "
                    + ", ".join(bad_nar_tokens[:5])
                ),
            )

        # B2 Superseded Re-Masking: submitting a new revision immediately hides old approval
        if case_state.frozen_fingerprint_sha256 is not None:
            case_state.revision += 1
            case_state.authority_generation += 1
            store.invalidate_idempotency(sme_id)
        case_state.advice_visible = False
        case_state.review_status = ReviewStatusEnum.PENDING_REVIEW
        case_state.maker_id = _strip_zero_width(unicodedata.normalize("NFKC", payload.maker_id)).strip()
        case_state.prior_maker_ids.add(maker_norm)
        case_state.checker_id = None
        case_state.pinned_scenario_id = payload.scenario_id
        case_state.frozen_fingerprint_sha256 = store.current_fingerprint(
            sme_id, scenario_id=payload.scenario_id
        )

        masked_rm_notes, _ = mask_pii_first(payload.rm_notes)
        store.append_audit(
            sme_id,
            case_state.maker_id,
            "REVIEW_SUBMITTED",
            {
                "revision": case_state.revision,
                "scenario_id": payload.scenario_id,
                "r19b_a01_verified": payload.r19b_a01_verified,
                "frozen_fingerprint_sha256": case_state.frozen_fingerprint_sha256,
                "prompt_hash": payload.prompt_hash,
                "rm_notes": masked_rm_notes,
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
                "review_submit", sme_id, idempotency_key, payload_hash, resp.model_dump(mode="json")
            )
        return resp


@app.post("/api/v1/cases/{sme_id}/review/decide", response_model=ReviewStateResponse, tags=["Governance"])
def decide_review(
    sme_id: str,
    payload: ReviewDecisionRequest,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ReviewStateResponse:
    _require_case(sme_id)
    checker_norm = _normalize_actor_id(payload.checker_id, field_name="checker_id")
    payload_hash = hash_request_payload(payload.model_dump(mode="json"))

    with store.lock:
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
        maker_norm = _strip_zero_width(
            unicodedata.normalize("NFKC", case_state.maker_id or "")
        ).strip().casefold()
        if (maker_norm and checker_norm == maker_norm) or (
            checker_norm in case_state.prior_maker_ids
        ):
            raise HTTPException(
                status_code=403,
                detail="Vi phạm nguyên tắc 4 mắt: Checker không được trùng với Maker.",
            )

        # Reject backdated review_date before case assessment reference_date
        live_eval = _evaluate_case_live(sme_id, scenario_id=case_state.pinned_scenario_id)
        if payload.review_date is not None:
            ref_d = date.fromisoformat(
                str(live_eval["summary"].get("reference_date") or REFERENCE_DATE_DEFAULT)
            )
            if payload.review_date < ref_d:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"Ngày phê duyệt ({payload.review_date.isoformat()}) không hợp lệ vì nhỏ hơn "
                        f"ngày đánh giá hồ sơ ({ref_d.isoformat()})."
                    ),
                )

        gov_now = store.build_governance(
            sme_id,
            review_date=payload.review_date.isoformat() if payload.review_date else None,
        )

        # AC-08-01b: Reject / Request Changes require non-empty reason (strip invisible chars)
        clean_comment = _strip_zero_width(payload.comment).strip()
        if payload.action in ("REJECT", "REQUEST_CHANGES") and not clean_comment:
            raise HTTPException(
                status_code=409,
                detail="Từ chối hoặc Yêu cầu bổ sung bắt buộc nhập lý do nhận xét (AC-08-01b).",
            )

        # B2 Pre-Decision Blocking Lock (HTTP 409)
        if payload.action == "APPROVE":
            if not (case_state.consent.customer_data and case_state.consent.cic_app_c1):
                raise HTTPException(
                    status_code=409,
                    detail="Pre-Decision Blocking Lock: khách hàng đã rút lại đồng ý consent.",
                )
            if (
                payload.expected_authority_generation is not None
                and payload.expected_authority_generation != case_state.authority_generation
            ):
                raise HTTPException(
                    status_code=409,
                    detail="Pre-Decision Blocking Lock: authority_generation đã thay đổi; vui lòng tải lại hồ sơ.",
                )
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
            if not gov_now.sla_deadline_ok:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"Pre-Decision Blocking Lock (AC-08-03 SLA): ngày duyệt + thời gian giải ngân "
                        f"({gov_now.disbursement_days} ngày) vượt quá hạn chi còn lại."
                    ),
                )
            if live_eval["decision"].r19b_flag and not payload.r19b_a01_verified:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Pre-Decision Blocking Lock (R-19b): hồ sơ có cờ kiểm soát persistent-gap/A-01; "
                        "cần r19b_a01_verified=true sau khi xác minh lịch trả gốc."
                    ),
                )

            case_state.review_status = ReviewStatusEnum.APPROVED
            case_state.advice_visible = True
            msg = "Đã phê duyệt hồ sơ (advice_visible=True)."
        elif payload.action == "REJECT":
            case_state.review_status = ReviewStatusEnum.REJECTED
            case_state.advice_visible = False
            store.invalidate_idempotency(sme_id)
            msg = "Đã từ chối hồ sơ (Monotonic Re-Masking: advice_visible=False)."
        else:
            case_state.review_status = ReviewStatusEnum.CHANGES_REQUESTED
            case_state.advice_visible = False
            store.invalidate_idempotency(sme_id)
            msg = "Yêu cầu bổ sung hồ sơ (Monotonic Re-Masking: advice_visible=False)."

        case_state.checker_id = _strip_zero_width(
            unicodedata.normalize("NFKC", payload.checker_id)
        ).strip()
        masked_comment, _ = mask_pii_first(payload.comment)
        store.append_audit(
            sme_id,
            case_state.checker_id,
            f"REVIEW_{payload.action}",
            {
                "revision": case_state.revision,
                "advice_visible": case_state.advice_visible,
                "override_sla_confirmed": payload.override_sla_confirmed,
                "r19b_a01_verified": payload.r19b_a01_verified,
                "review_date": payload.review_date.isoformat() if payload.review_date else None,
                "frozen_fingerprint_sha256": case_state.frozen_fingerprint_sha256,
                "comment": masked_comment,
            },
        )
        gov = store.build_governance(
            sme_id,
            review_date=payload.review_date.isoformat() if payload.review_date else None,
        )
        resp = ReviewStateResponse(sme_id=sme_id, governance=gov, message_vi=msg)
        if idempotency_key:
            store.save_idempotent_response(
                "review_decide", sme_id, idempotency_key, payload_hash, resp.model_dump(mode="json")
            )
        return resp


@app.get("/api/v1/cases/{sme_id}/audit", response_model=AuditLogResponse, tags=["Governance"])
def get_audit_log(
    sme_id: str,
    role: Annotated[RoleEnum, Query()] = RoleEnum.RM,
    x_actor_sme_id: Annotated[str | None, Header(alias="X-Actor-SME-ID")] = None,
) -> AuditLogResponse:
    _require_case(sme_id)
    _enforce_sme_actor_isolation(sme_id, role, x_actor_sme_id)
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
    _require_case(sme_id)
    _enforce_sme_actor_isolation(sme_id, role, x_actor_sme_id)
    gov = store.build_governance(sme_id)
    if role == RoleEnum.SME and not gov.advice_visible:
        raise HTTPException(
            status_code=403,
            detail="Báo cáo tư vấn bị khóa cho tới khi Credit Checker phê duyệt và còn hiệu lực consent.",
        )
    live = _evaluate_case_live(sme_id, scenario_id=gov.pinned_scenario_id)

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
