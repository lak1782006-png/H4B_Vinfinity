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

from backend.mock_data import DEMO_CASE_SPECS
from backend.schemas import (
    AnalyzeResponse,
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
    GuideActionItem,
    GuideChatRequest,
    GuideChatResponse,
    HealthResponse,
    MLSignals,
    ReportResponse,
    ReviewDecisionRequest,
    ReviewStateResponse,
    ReviewStatusEnum,
    RoleEnum,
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
    scan_cross_sme_leakage,
    scan_multi_turn_injection,
    store,
    utc_now_iso,
)
from src.agent.legal_rag import get_known_doc_ids, query_legal_rag, select_case_citations
from src.agent.llm_gateway import LLMRequest
from src.agent.next_steps import build_next_step_playbook
from src.agent.orchestrator import (
    PROMPT_TEMPLATE_SHA256,
    PROMPT_VERSION,
    AgentOrchestrator,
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
    _strip_zero_width,
    collect_allowed_numbers,
    verify_numbers,
)
from src.core.params import REFERENCE_DATE_DEFAULT, get_methodology_metadata
from src.core.policy import evaluate_decision
from src.ml.pipeline import compute_ml_signals

orchestrator = AgentOrchestrator()

app = FastAPI(
    title="CashCompass API — Team VINfinity (Hack4Biz 2026 Round 2)",
    version="0.3.0-agent-ml-live",
    description=(
        "API Contract (D-11) covering Layer A (BRD Deterministic Core), "
        "Layer B (D-13 Cold-Start ML + Versioned Legal RAG + AI Orchestrator), "
        "and Layer C (Red-Team B1–B5 Governance)."
    ),
)

_DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
_EXTRA_CORS_ORIGINS = [
    o.strip().rstrip("/")
    for o in os.getenv("CORS_ALLOW_ORIGINS", "").split(",")
    if o.strip()
]
_CORS_ALLOW_ORIGINS = list(dict.fromkeys([*_DEFAULT_CORS_ORIGINS, *_EXTRA_CORS_ORIGINS]))

app.add_middleware(
    CORSMiddleware,
    allow_origins=_CORS_ALLOW_ORIGINS,
    allow_origin_regex=r"^https://[a-z0-9-]+\.vercel\.app$",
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
    bundle: dict[str, Any] | None = None,
) -> MLSignals:
    """Compute D-13 Cold-Start ML signals (BRD v2.9 §9.3C compliant, zero future leakage)."""
    eff_bundle = bundle if bundle is not None else {"case": case or {}}
    return compute_ml_signals(sme_id, eff_bundle, cf, wc)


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
    ml_signals = _build_default_ml_signals(sme_id, cf, wc, eval_res["case"], eval_res["bundle"])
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
        version="0.3.0-agent-ml-live",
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
            "next_step_playbook": build_next_step_playbook(
                sme_id=sme_id,
                role=role,
                pre_approval_sme=False,
                gov=gov,
                gap=gap,
                decision=decision,
            ),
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
    if role == RoleEnum.SME and not store.build_governance(sme_id).advice_visible:
        raise HTTPException(
            status_code=403,
            detail="Khách hàng SME chưa được sử dụng phân tích Call-Note trước khi phê duyệt.",
        )
    masked_note, redactions = mask_pii_first(payload.raw_note)

    warnings: list[str] = []
    if redactions > 0:
        warnings.append(f"Đã tự động che {redactions} trường PII trước khi trích xuất.")

    extracted, parse_warnings = orchestrator.parse_call_note_assisted(masked_note)
    warnings.extend(parse_warnings)

    # Defensive guard: never carry stale invoice_id / bill_id when delay/extension is 0
    invoice_id = extracted["invoice_id"] if extracted["ar_delay_weeks"] > 0 else None
    if invoice_id and re.search(r"to[àa]n\s*b[ộo]|all\s+receipts", masked_note, re.IGNORECASE):
        if not re.search(r"\bAR-[A-Z0-9-]+\b", masked_note, re.IGNORECASE):
            invoice_id = None
    bill_id = extracted["bill_id"] if extracted["supplier_extension_days"] > 0 else None

    req = WhatIfRequest(
        ar_delay_weeks=extracted["ar_delay_weeks"],
        supplier_extension_days=extracted["supplier_extension_days"],
        revenue_shock_pct=extracted["revenue_shock_pct"],
        owner_equity_vnd=extracted["owner_equity_vnd"],
        invoice_id=invoice_id,
        bill_id=bill_id,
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


_VI_DIACRITIC_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.IGNORECASE,
)

_EN_PRODUCT_NAMES = {
    "P-VPB-FACT": "VPBank Domestic Factoring",
    "P-VPB-REV": "VPBank Revolving Working Capital",
    "P-VPB-TERM": "VPBank Term Loan",
    "P-VPB-OD": "VPBank Overdraft",
    "P-VPB-HKD": "VPBank Household Business Loan",
    "P-MB-WC": "Market Working Capital Term Loan",
}


def _fmt_vnd_en(val: float | None) -> str:
    if val is None:
        return "0 VND"
    return f"{round(float(val)):,} VND"


def _build_deterministic_en_chat_reply(
    sme_id: str,
    role: RoleEnum,
    live: dict[str, Any],
    pre_approval_sme: bool,
) -> str:
    gap = live["gap"]
    dec = live["decision"]
    summary = live["summary"]
    need_vnd = int(gap.need_with_buffer_26w_vnd)
    deficit_vnd = abs(int(gap.min_26w_bal_vnd))
    buffer_vnd = int(gap.safety_buffer_vnd)
    min_week = int(gap.min_26w_week)
    rec_week = gap.recovery_week
    need_date = str(gap.need_date or "N/A")
    days_left = gap.days_until_need_date
    days_note = f" ({days_left} days left)" if days_left is not None else ""

    lines = [
        f"Here is the verified working-capital summary for **{sme_id}**:",
        "",
        "1. **Cash-Flow & Funding Need (Verified)**",
        f"- **Peak shortfall (26 weeks):** {_fmt_vnd_en(deficit_vnd)} (trough in week {min_week}).",
        f"- **Safety buffer:** {_fmt_vnd_en(buffer_vnd)}.",
        f"- **Total funding need with buffer:** {_fmt_vnd_en(need_vnd)} (needed by {need_date}{days_note}).",
        (
            f"- **Projected recovery week:** Week {rec_week}."
            if rec_week is not None
            else "- **Projected recovery:** Cash balance does not recover above the safety buffer within 26 weeks."
        ),
    ]

    if pre_approval_sme:
        lines.extend(
            [
                "",
                "2. **Next Steps**",
                "- Enable both required permissions (cash-flow data and credit check) in **Files** and wait for independent review before financing recommendations are released.",
                "- You can continue exploring your 26-week forecast and What-if scenarios in the meantime.",
            ]
        )
        return "\n".join(lines)

    rec_val = dec.recommendation_type.value
    rec_label = {
        "FINANCE": "Financing recommended",
        "NON_CREDIT_FIRST": "Non-credit actions recommended first",
        "DO_NOT_BORROW_STRUCTURAL": "Structural loss — borrowing not recommended",
    }.get(rec_val, "Under review")

    lines.extend(["", "2. **Recommended Option**", f"- **Recommendation:** {rec_label}."])
    primary = dec.primary_product
    if primary is not None:
        p_name = _EN_PRODUCT_NAMES.get(primary.product_id, "Working capital facility")
        lines.extend(
            [
                f"- **Primary option:** {p_name}.",
                f"- **Indicative limit:** {_fmt_vnd_en(primary.recommended_limit_vnd)} ({primary.coverage_pct:.1f}% coverage).",
                f"- **Reference annual rate:** {primary.interest_rate_pct:.2f}%/year.",
                f"- **Estimated disbursement time:** {primary.disbursement_days} days.",
                f"- **Estimated financing cost:** {_fmt_vnd_en(dec.blended_plan.estimated_interest_cost_vnd)}.",
            ]
        )
    elif rec_val == "DO_NOT_BORROW_STRUCTURAL":
        gm = summary.get("gross_margin_pct")
        opex = summary.get("opex_pct")
        if gm is not None and opex is not None:
            lines.append(
                f"- Gross margin ({float(gm):.2f}%) is below operating expense ratio ({float(opex):.2f}%). Prioritize collecting overdue receivables and reviewing operating costs before considering new borrowing."
            )
        else:
            lines.append(
                "- Prioritize collecting overdue receivables, negotiating supplier payment terms, and reviewing operating costs before considering new borrowing."
            )

    if role != RoleEnum.SME and dec.vpbank_alternative is not None:
        alt = dec.vpbank_alternative
        alt_name = _EN_PRODUCT_NAMES.get(alt.product_id, "VPBank alternative facility")
        be = f", break-even rate {alt.break_even_rate_pct:.2f}%/year" if alt.break_even_rate_pct is not None else ""
        lines.append(
            f"- **Internal RM benchmark:** {alt_name} ({alt.disbursement_days} days{be})."
        )

    lines.extend(
        [
            "",
            "*Note: This is a pre-screened analytical summary for review, not a loan approval commitment.*",
        ]
    )
    return "\n".join(lines)


def _localize_chat_reply_en(
    reply_vi: str,
    sme_id: str,
    role: RoleEnum,
    live: dict[str, Any],
    pre_approval_sme: bool,
) -> str:
    fallback = _build_deterministic_en_chat_reply(sme_id, role, live, pre_approval_sme)
    cfg = orchestrator.gateway.config
    if not (cfg.gemini_api_key or cfg.openai_api_key):
        return fallback

    sme_rule = (
        "Strictly omit any internal RM break-even pricing (never mention 9.77% or RAROC)."
        if role == RoleEnum.SME
        else "Keep any RM-only benchmark numbers exact if present in the source."
    )
    system_prompt = (
        "Translate the Vietnamese banking assistant reply into concise, clear, natural English. "
        "Preserve EVERY numeric figure, VND amount, percentage, week number, and date EXACTLY as written "
        "(you may replace dot thousands separators with commas for VND, e.g. 4.035.000.000 -> 4,035,000,000). "
        "Replace internal codes with plain English: FINANCE -> Financing recommended, "
        "DO_NOT_BORROW_STRUCTURAL -> Structural loss — borrowing not recommended, "
        "NON_CREDIT_FIRST -> Non-credit actions first, "
        "P-VPB-FACT -> VPBank Domestic Factoring, P-VPB-REV -> VPBank Revolving Working Capital, "
        "P-MB-WC -> Market Working Capital Term Loan. "
        "Omit raw snake_case flags such as persistent_gap_flag or recurrence_flag. "
        "Never promise or imply loan approval. "
        f"{sme_rule} "
        "Output ONLY the translated English markdown."
    )
    res = orchestrator.gateway.generate(
        LLMRequest(
            prompt=reply_vi,
            system_instruction=system_prompt,
            temperature=0.0,
            deterministic_fallback_text=fallback,
        )
    )
    if res.provider_used == "deterministic_fallback":
        return fallback
    en_text = (res.content or "").strip()

    if not en_text:
        return fallback
    if len(_VI_DIACRITIC_RE.findall(en_text)) > 2:
        return fallback
    if find_approval_violations(en_text):
        return fallback
    if role == RoleEnum.SME:
        low = en_text.lower()
        if "9.77" in low or "9,77" in low or "raroc" in low:
            return fallback
        if pre_approval_sme and any(k in low for k in ("vpbank domestic factoring", "p-vpb-fact", "p-vpb-rev", "13.7%")):
            return fallback
    if any(code in en_text for code in ("DO_NOT_BORROW_STRUCTURAL", "persistent_gap_flag", "recurrence_flag")):
        return fallback

    allowed_nums = collect_allowed_numbers(
        case_summary=live["summary"],
        gap_metrics=live["gap"],
        decision=None if pre_approval_sme else live["decision"],
        cashflow_26w=live["cashflow_26w"],
        wc_metrics=live["wc"],
        trace=live["dec_res"],
    )
    ok, _bad = verify_numbers(en_text, allowed_nums, trusted_doc_ids=get_known_doc_ids())
    if not ok:
        return fallback
    return en_text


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
    en = payload.lang == "en"

    # B5 Mandatory Ordering: PII-First Masking -> Multi-Turn History Injection Scan
    masked_msg, redactions = mask_pii_first(payload.message)
    masked_history: list[str] = []
    for turn in payload.history:
        m_turn, turn_red = mask_pii_first(turn.content)
        redactions += turn_red
        masked_history.append(m_turn)

    stateless_sme_unlocked = (
        payload.role == RoleEnum.SME and bool(payload.sme_self_service_consent)
    )
    pre_approval_sme = (
        payload.role == RoleEnum.SME
        and not gov.advice_visible
        and not stateless_sme_unlocked
    )
    gov_for_chat = (
        gov.model_copy(update={"advice_visible": True})
        if stateless_sme_unlocked
        else gov
    )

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
                "Request blocked by security guardrails: detected an attempt to override system instructions. "
                "Please ask a valid question about cash flow or financing options."
                if en
                else (
                    "Yêu cầu bị từ chối bởi cổng bảo mật: phát hiện dấu hiệu ghi đè chỉ thị hệ thống "
                    "trong hội thoại. Vui lòng đặt câu hỏi về dòng tiền hoặc điều kiện tài trợ hợp lệ."
                )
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
                f"Blocked under data-isolation policy (VPBank Red Line #4): cannot access or "
                f"reference another case ({', '.join(foreign_smes)}) during the {sme_id} session."
                if en
                else (
                    f"Từ chối theo nguyên tắc cô lập dữ liệu (VPBank Red Line #4): không được dùng hoặc "
                    f"truy vấn dữ liệu của hồ sơ khác ({', '.join(foreign_smes)}) trong phiên làm việc {sme_id}."
                )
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
                "This request requires data not present in the System of Record or asks for a rate/approval commitment beyond scope. "
                "The system does not guess figures and has logged the query for RM review."
                if en
                else (
                    "Thiếu dữ liệu trên System of Record hoặc yêu cầu vượt thẩm quyền cam kết lãi suất; "
                    "hệ thống không tự suy đoán số liệu và đã ghi nhận để RM/Knowledge Base xử lý."
                )
            ),
            citations=query_legal_rag(
                masked_msg,
                context_tags=["red_lines", "approval", "hkd"],
                top_k=2,
            ),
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
                provider_used="deterministic_fallback",
            ),
            used_tools=["log_unanswered_query"],
        )

    agent_res = orchestrator.run_chat(
        sme_id=sme_id,
        role=payload.role,
        persona=payload.persona,
        masked_message=masked_msg,
        masked_history=masked_history,
        live_eval=live,
        gov=gov_for_chat,
    )

    reply_text = (
        _localize_chat_reply_en(
            agent_res.reply,
            sme_id=sme_id,
            role=payload.role,
            live=live,
            pre_approval_sme=pre_approval_sme,
        )
        if en
        else agent_res.reply
    )

    if not stateless_sme_unlocked:
        store.append_audit(
            sme_id,
            payload.role.value,
            "AI_CHAT_ANSWERED",
            {
                "persona": payload.persona.value,
                "lang": payload.lang,
                "pre_approval_firewall_applied": pre_approval_sme,
                "pii_redactions": redactions,
                "numbers_verified": agent_res.numbers_verified,
                "critic_remediated": agent_res.critic_remediated,
                "unverified_tokens": agent_res.unverified_tokens,
                "used_tools": agent_res.used_tools,
                "provider_used": agent_res.provider_used,
                "trace_id": agent_res.trace_id,
                "prompt_version": PROMPT_VERSION,
                "prompt_sha256": PROMPT_TEMPLATE_SHA256,
            },
        )

    return ChatResponse(
        sme_id=sme_id,
        reply=reply_text,
        citations=agent_res.citations,
        guardrails=GuardrailReport(
            pii_masked=True,
            pii_redactions=redactions,
            injection_blocked=False,
            multi_turn_scanned=True,
            hypothetical_quarantined=True,
            numbers_verified=agent_res.numbers_verified,
            critic_remediated=agent_res.critic_remediated,
            pre_approval_firewall_applied=pre_approval_sme,
            provider_used=agent_res.provider_used,
        ),
        used_tools=agent_res.used_tools,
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
        nar_ok, bad_nar_tokens = verify_numbers(
            payload.narrative,
            allowed_nums,
            trusted_doc_ids=get_known_doc_ids(),
        )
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
        citations=select_case_citations(live["summary"], decision, pre_approval_sme=False, top_k=4),
    )


_GUIDE_ESCALATE_TERMS = (
    "bỏ qua kiểm tra",
    "vượt quyền",
    "duyệt vay ngay",
    "miễn cic",
    "miễn kiểm tra",
    "sửa lãi suất",
    "giải ngân ngay",
    "chuyển tiền ngay",
    "override",
    "bypass",
    "approve loan",
    "waive cic",
    "khiếu nại",
    "cskh",
    "hotline",
    "tổng đài",
    "liên hệ nhân viên",
    "contact support",
)


def _select_guide_actions(
    message: str,
    route: str,
    active_case_id: str | None,
    lang: str,
) -> list[GuideActionItem]:
    ql = message.lower()
    en = lang == "en"
    cid = (active_case_id or "").upper() if active_case_id in DEMO_ORDER else None
    if any(k in ql for k in ("1338", "hộ kinh doanh", "thứ bảy", "gấp")):
        cid = "SME1338"
    elif any(k in ql for k in ("0007", "vận tải", "lỗ cấu trúc", "không vay")):
        cid = "SME0007"
    elif any(k in ql for k in ("0009", "nhập hàng", "phân phối", "đối chứng")):
        cid = "SME0009"
    elif any(k in ql for k in ("1091", "cơ khí", "trả chậm", "bao thanh toán")):
        cid = "SME1091"

    target_case = cid or "SME1091"
    if any(k in ql for k in ("mô phỏng", "giả định", "kịch bản", "call note", "ghi chú", "trễ", "gia hạn", "what-if", "what if")):
        return [
            GuideActionItem(
                label=f"Open {target_case} simulator" if en else f"Mở mô phỏng {target_case}",
                hash=f"#/forecast/{target_case}/sim",
            ),
            GuideActionItem(
                label="Quick try-it" if en else "Thử mô phỏng nhanh",
                hash="#/try",
            ),
        ]
    if any(k in ql for k in ("duyệt", "checker", "4 mắt", "trình", "phát hành", "sla", "review")):
        return [
            GuideActionItem(
                label=f"Open {target_case} review" if en else f"Mở kiểm duyệt {target_case}",
                hash=f"#/advice/{target_case}",
            ),
            GuideActionItem(
                label="3-role linked demo" if en else "Demo liên thông 3 vai",
                hash=f"#/linked/advice/{target_case}",
            ),
        ]
    if any(k in ql for k in ("quyền", "đồng ý", "consent", "rút quyền", "chủ doanh nghiệp", "owner", "tour")):
        return [
            GuideActionItem(
                label="Choose role" if en else "Chọn vai trò trải nghiệm",
                hash="#/demo",
            ),
            GuideActionItem(
                label=f"Owner view {target_case}" if en else f"Cổng chủ DN {target_case}",
                hash=f"#/owner/{target_case}",
            ),
        ]
    if cid or any(k in ql for k in ("dự báo", "dòng tiền", "thiếu vốn", "thiếu hụt", "so sánh", "lãi suất", "forecast")):
        return [
            GuideActionItem(
                label=f"Forecast {target_case}" if en else f"Xem dự báo {target_case}",
                hash=f"#/forecast/{target_case}",
            ),
            GuideActionItem(
                label=f"Compare options {target_case}" if en else f"So sánh phương án {target_case}",
                hash=f"#/forecast/{target_case}/compare",
            ),
        ]
    if "rm" in route.lower():
        return [
            GuideActionItem(
                label="Open SME1091 forecast" if en else "Mở dự báo SME1091",
                hash="#/forecast/SME1091",
            ),
            GuideActionItem(
                label="Open SME1338 urgent case" if en else "Xem hồ sơ gấp SME1338",
                hash="#/forecast/SME1338",
            ),
        ]
    return [
        GuideActionItem(label="Explore 4 stories" if en else "Khám phá 4 tình huống", hash="#/demo"),
        GuideActionItem(label="RM Portfolio" if en else "Mở Danh mục RM", hash="#/rm"),
    ]


def _build_contextual_guide_fallback(
    masked_msg: str,
    route: str,
    active_case_id: str | None,
    role: RoleEnum,
    lang: str,
) -> tuple[str, list[GuideActionItem]]:
    ql = masked_msg.lower()
    en = lang == "en"
    actions = _select_guide_actions(masked_msg, route, active_case_id, lang)
    is_sme = role == RoleEnum.SME

    if any(k in ql for k in ("1338", "hộ kinh doanh", "thứ bảy", "gấp")):
        reply = (
            "### SME1338 · Household business urgent bill\n"
            "- **Funding need:** **368,000,000 VND** (peak shortfall **337,999,000 VND** in Week 1, due 05/12/2026).\n"
            "- **Recommended next step:** Open **What-if Simulator** and test a **15-day** supplier extension on bill `AP-SME1338-0037` (reduces need to **352,000,000 VND**), and verify missing business registration + CIC authorization."
            if en
            else "### SME1338 · Hộ kinh doanh cần vốn gấp\n"
            "- **Nhu cầu vốn:** **368.000.000 VND** (thiếu hụt lớn nhất **337.999.000 VND** ngay tuần 1, hạn trả 05/12/2026).\n"
            "- **Gợi ý hành động ngay:** Mở mục **Mô phỏng** thử gia hạn hóa đơn `AP-SME1338-0037` thêm **15 ngày** (nhu cầu giảm còn **352.000.000 VND**), đồng thời bổ sung giấy đăng ký hộ kinh doanh và xác nhận nguồn trả nợ."
        )
    elif any(k in ql for k in ("0007", "vận tải", "lỗ cấu trúc", "không vay")):
        reply = (
            "### SME0007 · Do not borrow (structural loss)\n"
            "- Gross margin (**15.24%**) trails operating expense ratio (**25.14%**), so cash keeps falling through Week 26.\n"
            "- **Recommendation:** Prioritize collecting **192,864,000 VND** overdue receivables, review freight pricing and operating costs before considering any new loan."
            if en
            else "### SME0007 · Không nên vay (lỗ cấu trúc vận hành)\n"
            "- Biên lợi nhuận gộp (**15,24%**) thấp hơn tỷ lệ chi phí vận hành (**25,14%**), nên vay thêm sẽ làm số dư cuối tuần 26 âm sâu hơn.\n"
            "- **Gợi ý hành động ngay:** Ưu tiên thu hồi **192.864.000 VND** công nợ quá hạn, rà soát lại giá cước và chi phí vận hành trước khi xem xét vay vốn hoặc bổ sung vốn chủ."
        )
    elif any(k in ql for k in ("0009", "nhập hàng", "phân phối", "đối chứng")):
        vpb_note_vi = (
            " *(Đối chứng nội bộ RM: phương án VPBank `P-VPB-REV` có lãi suất hòa vốn **9,77%/năm**.)*"
            if not is_sme
            else ""
        )
        vpb_note_en = (
            " *(RM benchmark: `P-VPB-REV` break-even rate **9.77%/year**.)*"
            if not is_sme
            else ""
        )
        reply = (
            "### SME0009 · Seasonal inventory funding\n"
            "- **Funding need:** **5,306,000,000 VND** (trough Week 4, recovery Week 21).\n"
            f"- **Option overview:** Compare market term loan (`P-MB-WC`, 10 days, 10.36%) against VPBank alternative (`P-VPB-REV`, 8 days){vpb_note_en}, and negotiate supplier extensions before borrowing."
            if en
            else "### SME0009 · Nhập hàng trước mùa bán\n"
            "- **Nhu cầu vốn:** **5.306.000.000 VND** (đáy dòng tiền tuần 4, hồi phục dự kiến tuần 21).\n"
            f"- **Gợi ý hành động ngay:** Đối chiếu gói vay thị trường (`P-MB-WC`, giải ngân 10 ngày, **10,36%**) với phương án VPBank thay thế (`P-VPB-REV`, giải ngân 8 ngày){vpb_note_vi}, đồng thời xác nhận rõ hóa đơn nguồn trả nợ."
        )
    elif any(k in ql for k in ("1091", "cơ khí", "trả chậm", "bao thanh toán")) or active_case_id == "SME1091":
        reply = (
            "### SME1091 · Late customer payments\n"
            "- **Funding need:** **4,035,000,000 VND** (trough Week 4, recovery Week 11). Domestic factoring (`P-VPB-FACT`) covers 100% over 54 days (~**97,923,370 VND** cost).\n"
            "- **Pro tip:** Open **What-if Simulator** to compare delaying **1 invoice** (`AR-SME1091-0061`: stays **4,035,000,000 VND**) vs **all receipts +14 days** (jumps to **8,001,000,000 VND**)."
            if en
            else "### SME1091 · Khách hàng trả chậm\n"
            "- **Nhu cầu vốn:** **4.035.000.000 VND** (đáy tuần 4, hồi phục tuần 11). Gói bao thanh toán nội địa VPBank đáp ứng **100%** trong 54 ngày (chi phí ước tính **97.923.370 VND**).\n"
            "- **Gợi ý thông minh:** Bạn nên so sánh phương án **chiết khấu thu sớm 1,5%** (**82.785.000 VND**, tiết kiệm ~15,1 triệu) với bao thanh toán, và thử **Mô phỏng kịch bản** để xem tác động nếu toàn bộ khách hàng cùng trả trễ 14 ngày (**8.001.000.000 VND**)."
        )
    elif any(k in ql for k in ("mô phỏng", "giả định", "kịch bản", "call note", "ghi chú", "what-if", "what if")):
        reply = (
            "### How to test scenarios & call notes\n"
            "- Open **What-if** inside any case.\n"
            "- Paste an RM call note at the top and press **Enter** to auto-extract assumptions.\n"
            "- Click **Load into scenario form** and **Run scenario** to compare the 26-week balance chart against the baseline."
            if en
            else "### Cách chạy kịch bản giả định & ghi chú cuộc gọi\n"
            "- Vào tab **Mô phỏng** trong hồ sơ cần kiểm tra (hoặc bấm nút **Mở mô phỏng** bên dưới).\n"
            "- Dán ghi chú cuộc gọi vào ô trên cùng rồi bấm **Enter** để trợ lý tự tách thông số.\n"
            "- Nhấn **Nạp vào biểu mẫu giả định** → **Tính kịch bản** để so sánh trực tiếp hai đường dòng tiền 26 tuần."
        )
    elif any(k in ql for k in ("duyệt", "checker", "4 mắt", "trình", "phát hành", "sla", "review")):
        reply = (
            "### 4-eye independent review workflow\n"
            "- **RM** verifies documents and clicks **Submit for review**.\n"
            "- An independent **Checker** (different person) checks the SLA disbursement deadline and approves, returns, or rejects.\n"
            "- Only approved advice with active consent becomes visible to the business owner."
            if en
            else "### Quy trình kiểm duyệt độc lập 4 mắt (RM → Checker)\n"
            "- **RM** đối chiếu chứng từ, kiểm tra ghi chú và bấm **Gửi Checker**.\n"
            "- **Checker độc lập** (khác người lập) kiểm tra ngày giải ngân theo hạn SLA rồi chọn **Duyệt và phát hành**, **Trả chỉnh sửa** hoặc **Từ chối**.\n"
            "- Chỉ bản đã duyệt và còn đủ quyền đồng ý dữ liệu mới hiển thị sang cổng chủ doanh nghiệp."
        )
    elif any(k in ql for k in ("quyền", "đồng ý", "consent", "rút quyền", "chủ doanh nghiệp", "owner", "tour")):
        reply = (
            "### Data consent & Owner portal\n"
            "- CashCompass separates two permissions: **Cash-flow data** and **CIC inquiry**.\n"
            "- Withdrawing either permission immediately locks advice and clears drafts."
            if en
            else "### Quản lý quyền dữ liệu & Cổng Chủ doanh nghiệp\n"
            "- CashCompass tách bạch hai quyền: **Dữ liệu dòng tiền** và **Tra cứu CIC**.\n"
            "- Chủ doanh nghiệp có thể rút quyền bất kỳ lúc nào — hệ thống sẽ khóa ngay nội dung tư vấn và xóa bản nháp."
        )
    else:
        reply = (
            "### Suggested next steps in CashCompass\n"
            "- **Looking for funding need?** Open **RM Portfolio** or pick one of the 4 cases to inspect its 26-week balance chart.\n"
            "- **Testing late payments or supplier extensions?** Use the **What-if Simulator** (Enter-to-extract from call notes).\n"
            "- **Checking approval readiness?** Walk through **RM → Checker** 4-eye review.\n"
            "Tell me your industry or case goal and I'll recommend the exact next step!"
            if en
            else "### Gợi ý tư vấn nhanh trên CashCompass\n"
            "Dựa trên câu hỏi của bạn, tôi đề xuất 3 hướng hành động thực tế nhất:\n"
            "- **Cần biết khi nào thiếu tiền:** Mở **Danh mục RM** hoặc chọn 1 trong 4 hồ sơ mẫu để xem đáy dòng tiền 26 tuần.\n"
            "- **Muốn thử rủi ro trả chậm / giãn nợ:** Vào **Mô phỏng** và dán ghi chú cuộc gọi (bấm **Enter** để tự tách thông số).\n"
            "- **Muốn kiểm soát phương án trước khi vay:** Đối chiếu **so sánh phương án vay vs không vay** rồi trình duyệt 4 mắt RM → Checker.\n\n"
            "Bạn đang quan tâm đến **tình huống doanh nghiệp cụ thể nào** (trả chậm, nhập hàng mùa vụ, lỗ vận hành hay hóa đơn gấp)?"
        )
    return reply, actions


@app.post("/api/v1/assistant/guide", response_model=GuideChatResponse, tags=["AI Advisory"])
def assistant_guide_chat(payload: GuideChatRequest) -> GuideChatResponse:
    """Context-aware CashCompass Copilot (Gemini-primary + smart deterministic fallback)."""
    masked_msg, redactions = mask_pii_first(payload.message)
    ql = masked_msg.lower()
    en = payload.lang == "en"

    # Strict scope / escalation boundary
    if any(term in ql for term in _GUIDE_ESCALATE_TERMS):
        reply = (
            "This request goes beyond CashCompass's automated advisory permissions (we analyze cash flow and support review workflows, never bypass checks or approve loans directly). "
            "Please contact **VPBank SME Customer Support (24/7)**: Hotline **1900 234 568** or Email **chamsocdoanhnghiep@vpbank.com.vn**, or submit a callback request below."
            if en
            else "Yêu cầu này cần sự hỗ trợ trực tiếp từ chuyên viên hoặc vượt quá phạm vi tự động của trợ lý (CashCompass hỗ trợ phân tích & trình duyệt, không tự động duyệt vay hay bỏ qua kiểm tra an toàn). "
            "Bạn có thể liên hệ ngay **CSKH VPBank SME (24/7)**: Hotline **1900 234 568** · Email **chamsocdoanhnghiep@vpbank.com.vn**, hoặc gửi phiếu yêu cầu gọi lại ngay bên dưới."
        )
        return GuideChatResponse(
            reply=reply,
            suggested_actions=[],
            escalate_cskh=True,
            provider_used="deterministic_fallback",
            pii_redacted=redactions > 0,
        )

    fallback_reply, actions = _build_contextual_guide_fallback(
        masked_msg, payload.route, payload.active_case_id, payload.role, payload.lang
    )

    is_sme = payload.role == RoleEnum.SME
    raroc_line = (
        ""
        if is_sme
        else "  - Lưu ý nội bộ RM cho SME0009: lãi suất hòa vốn cạnh tranh VPBank (P-VPB-REV) là 9,77%/năm.\n"
    )
    lang_rule = "Respond concisely in English." if en else "Trả lời ngắn gọn, tự nhiên, chuyên nghiệp bằng tiếng Việt."
    role_rule = (
        "Người dùng đang ở vai trò Chủ doanh nghiệp (SME): TUYỆT ĐỐI KHÔNG nhắc lãi suất hòa vốn nội bộ (9,77% / RAROC)."
        if is_sme
        else "Người dùng đang ở vai trò RM / nội bộ ngân hàng."
    )

    system_prompt = (
        "Bạn là Trợ lý AI thông minh của CashCompass (VPBank Hack4Biz 2026). "
        "Nhiệm vụ: hiểu rõ ngữ cảnh câu hỏi, dự đoán đúng điều người dùng đang cần, giải thích cách thao tác trên phần mềm và tư vấn tài chính vốn lưu động thực tế.\n"
        "QUY TẮC BẮT BUỘC:\n"
        "- KHÔNG BAO GIỜ trả lời 'tôi không biết', 'tôi chưa xác định rõ' hay từ chối chung chung với các câu hỏi về quản trị dòng tiền, kinh doanh SME, sản phẩm vay vốn lưu động hoặc cách dùng CashCompass. "
        "Nếu câu hỏi hơi mơ hồ, hãy chủ động suy luận ngữ cảnh gần nhất, đưa ra gợi ý cụ thể + 1 câu hỏi làm rõ thông minh ở cuối.\n"
        "- KHÔNG khẳng định khoản vay chắc chắn được duyệt, KHÔNG bịa số liệu.\n"
        "- Không dùng mã nội bộ như D-13, BF-01, SF-03, B(k), BRD.\n"
        f"- {role_rule}\n"
        f"- {lang_rule}\n"
        "- Định dạng Markdown gọn đẹp (gạch đầu dòng, **in đậm** ý chính/số tiền, tối đa ~140 từ).\n"
        "Dữ liệu 4 hồ sơ mẫu trong hệ thống:\n"
        "- SME1338 (Hộ kinh doanh dịch vụ B2B): cần gấp 368.000.000 VND (hạn 05/12/2026, thiếu 337.999.000 VND tuần 1). Gợi ý: thử gia hạn hóa đơn AP-SME1338-0037 thêm 15 ngày còn 352.000.000 VND.\n"
        "- SME1091 (Cơ khí chế tạo, khách trả chậm): cần 4.035.000.000 VND (đáy tuần 4, hồi phục tuần 11). Gói bao thanh toán nội địa VPBank (P-VPB-FACT, 54 ngày, chi phí ~97.923.370 VND). Chiết khấu thu sớm 1,5% tốn 82.785.000 VND. Nếu tất cả khoản thu trễ 14 ngày cần 8.001.000.000 VND.\n"
        "- SME0009 (Phân phối hàng tiêu dùng, nhập hàng mùa vụ): cần 5.306.000.000 VND (đáy tuần 4, hồi phục tuần 21). So sánh MB (10 ngày, 10,36%) và VPBank thay thế (8 ngày).\n"
        "- SME0007 (Vận tải, lỗ cấu trúc): biên gộp 15,24% < chi phí vận hành 25,14%. Khuyến nghị KHÔNG VAY, ưu tiên thu hồi 192.864.000 VND quá hạn & rà soát giá/chi phí.\n"
        f"{raroc_line}"
        "Các màn hình chính: Trang chủ (#overview), Chọn vai trò (#/demo), Danh mục RM (#/rm), Dự báo 26 tuần (#/forecast/{SME}), So sánh phương án (#/forecast/{SME}/compare), Mô phỏng kịch bản & tách ghi chú cuộc gọi (#/forecast/{SME}/sim), Trình duyệt 4 mắt RM-Checker (#/advice/{SME}), Cổng chủ DN (#/owner/{SME})."
    )

    hist_lines: list[str] = []
    for turn in payload.history[-6:]:
        safe_content, _ = mask_pii_first(turn.content)
        speaker = "Người dùng" if turn.role == "user" else "Trợ lý"
        hist_lines.append(f"{speaker}: {safe_content}")
    hist_text = "\n".join(hist_lines) if hist_lines else "(chưa có lịch sử)"

    user_prompt = (
        f"Ngữ cảnh hiện tại: route={payload.route}, active_case={payload.active_case_id or 'none'}, role={payload.role.value}.\n"
        f"Lịch sử gần nhất:\n{hist_text}\n\n"
        f"Câu hỏi người dùng: {masked_msg}\n"
        "Hãy trả lời thông minh, đúng ngữ cảnh và đưa ra bước hành động cụ thể."
    )

    llm_resp = orchestrator.gateway.generate(
        LLMRequest(
            prompt=user_prompt,
            system_instruction=system_prompt,
            temperature=0.35,
            max_output_tokens=700,
            deterministic_fallback_text=fallback_reply,
            mask_sensitive_data=True,
        )
    )
    reply_text = (llm_resp.content or "").strip() or fallback_reply
    if is_sme and "9.77" in reply_text.replace(",", "."):
        reply_text = fallback_reply

    return GuideChatResponse(
        reply=reply_text,
        suggested_actions=actions[:2],
        escalate_cskh=False,
        provider_used=llm_resp.provider_used,
        pii_redacted=redactions > 0,
    )
