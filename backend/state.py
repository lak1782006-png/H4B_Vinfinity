"""In-memory state, SHA-256 hash-chained audit trail, and B2/B3/B5 guardrails."""

from __future__ import annotations

import hashlib
import json
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from backend.schemas import (
    AuditEntry,
    ConsentState,
    ConsentTypeEnum,
    DecisionPackage,
    GovernanceState,
    ReviewStatusEnum,
    RoleEnum,
)
from src.core.cashflow import compute_cashflow_26w, compute_working_capital_metrics
from src.core.data_loader import DEMO_ORDER, case_exists, load_case_bundle, load_products
from src.core.governance import (
    compute_sla_status,
    detect_missing_data_or_rate_guarantee_query,
    find_approval_violations,
    hash_request_payload,
    mask_pii_first,
    sanitize_pre_approval_reply,
    scan_cross_sme_leakage,
    scan_multi_turn_injection,
)
from src.core.policy import evaluate_decision

__all__ = [
    "CaseRuntimeState",
    "ContractStore",
    "build_missing_data_notices",
    "detect_missing_data_or_rate_guarantee_query",
    "find_approval_violations",
    "hash_request_payload",
    "mask_pii_first",
    "mask_sme_decision",
    "sanitize_pre_approval_reply",
    "scan_cross_sme_leakage",
    "scan_multi_turn_injection",
    "store",
    "utc_now_iso",
]


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def mask_sme_decision(decision: DecisionPackage) -> DecisionPackage:
    """Strip internal RAROC break-even pricing from SME-facing product recommendations."""

    def _strip(opt: Any) -> Any:
        if opt is None:
            return None
        return opt.model_copy(update={"break_even_rate_pct": None})

    return decision.model_copy(
        update={
            "primary_product": _strip(decision.primary_product),
            "secondary_product": _strip(decision.secondary_product),
            "vpbank_alternative": _strip(decision.vpbank_alternative),
            "eligible_products": [_strip(opt) for opt in decision.eligible_products],
            "rejected_products": [_strip(opt) for opt in decision.rejected_products],
        }
    )


def build_missing_data_notices(
    spec_or_summary: dict[str, Any], gov: GovernanceState, role: RoleEnum
) -> list[str]:
    """Surface transparent System-of-Record gaps instead of silently fabricating data."""
    summary = spec_or_summary.get("summary", spec_or_summary)
    notices: list[str] = []
    missing_docs = int(summary.get("missing_docs_count", 0) or 0)
    if missing_docs > 0:
        if role == RoleEnum.SME and not gov.advice_visible:
            notices.append(
                "System of Record ghi nhận còn chứng từ cần bổ sung khi thẩm định; "
                "hệ thống không tự suy đoán hoặc bù đắp số liệu còn thiếu."
            )
        else:
            notices.append(
                f"System of Record ghi nhận còn thiếu {missing_docs} chứng từ hồ sơ; "
                "không tự suy đoán hoặc bù đắp số liệu thiếu."
            )
    if summary.get("loai_hinh") in ("HKD", "Hộ kinh doanh"):
        notices.append(
            "Hộ kinh doanh chưa có BCTC chuẩn mực đầy đủ — đánh giá dựa trên "
            "dòng tiền qua tài khoản ngân hàng/POS và hóa đơn điện tử trên SoR."
        )
    if not gov.consent.cic_legal_c2:
        notices.append(
            "Chưa có ủy quyền tra cứu CIC chính thức (Gate C2 — cic_legal_c2) "
            "cho bước thẩm định giải ngân Stage 6."
        )
    if not gov.sla_deadline_ok and gov.days_until_need_date is not None:
        notices.append(
            f"Thời gian giải ngân ({gov.disbursement_days} ngày) vượt quá hạn chi còn lại "
            f"({gov.days_until_need_date} ngày) — cần Checker xác nhận SLA hoặc luồng ưu tiên."
        )
    return notices


@dataclass
class CaseRuntimeState:
    consent: ConsentState = field(default_factory=ConsentState)
    review_status: ReviewStatusEnum = ReviewStatusEnum.DRAFT
    advice_visible: bool = False
    revision: int = 1
    frozen_fingerprint_sha256: str | None = None
    pinned_scenario_id: str | None = None
    maker_id: str | None = None
    checker_id: str | None = None
    scenarios: dict[str, dict[str, Any]] = field(default_factory=dict)
    audit_entries: list[AuditEntry] = field(default_factory=list)


class ContractStore:
    """In-memory governance & scenario state store for the FastAPI API Contract."""

    def __init__(self) -> None:
        self._cases: dict[str, CaseRuntimeState] = {}
        self._rate_buckets: dict[str, deque[float]] = {}
        self._idempotency_cache: dict[tuple[str, str, str], tuple[str, dict[str, Any]]] = {}
        self.reset()

    def reset(self) -> None:
        self._cases = {sme_id: CaseRuntimeState() for sme_id in DEMO_ORDER}
        self._rate_buckets = {}
        self._idempotency_cache = {}

    def check_rate_limit(
        self, client_key: str, limit_per_min: int, now_ts: float | None = None
    ) -> bool:
        """Sliding 60s window rate limiter; returns True if request is allowed."""
        if limit_per_min <= 0:
            return True
        now = time.monotonic() if now_ts is None else now_ts
        bucket = self._rate_buckets.setdefault(client_key, deque())
        cutoff = now - 60.0
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= limit_per_min:
            return False
        bucket.append(now)
        return True

    def get_idempotent_response(
        self, scope: str, sme_id: str, key: str, payload_hash: str
    ) -> tuple[str, dict[str, Any] | None]:
        """Look up idempotency key status: miss, hit, or conflict."""
        cache_key = (scope, sme_id, key)
        entry = self._idempotency_cache.get(cache_key)
        if entry is None:
            return "miss", None
        stored_hash, cached_response = entry
        if stored_hash != payload_hash:
            return "conflict", None
        return "hit", cached_response

    def save_idempotent_response(
        self,
        scope: str,
        sme_id: str,
        key: str,
        payload_hash: str,
        response_dict: dict[str, Any],
    ) -> None:
        """Store normalized response for safe idempotent retries."""
        self._idempotency_cache[(scope, sme_id, key)] = (payload_hash, response_dict)

    def get_case(self, sme_id: str) -> CaseRuntimeState:
        if sme_id not in self._cases:
            if not case_exists(sme_id):
                raise KeyError(sme_id)
            self._cases[sme_id] = CaseRuntimeState()
        return self._cases[sme_id]

    @staticmethod
    def _live_case_core(sme_id: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
        bundle = load_case_bundle(sme_id)
        case = bundle["case"]
        cf = compute_cashflow_26w(
            opening_balance_vnd=int(case["tien_kha_dung_vnd"]),
            weekly_rows=bundle["weekly_rows"],
            opex_month_vnd=int(case["chi_phi_van_hanh_thang_vnd"]),
            sme_id=sme_id,
            reference_date=str(case["reference_date"]),
            critical_payment_date=str(case.get("ngay_chi_trong_yeu") or ""),
            with_cfar=False,
        )
        wc = compute_working_capital_metrics(
            case,
            bundle["ar_rows"],
            bundle["ap_rows"],
            bundle.get("bank_inflows_12m_vnd"),
        )
        dec_res = evaluate_decision(bundle, cf, wc, load_products())
        return case, cf, dec_res

    def current_fingerprint(self, sme_id: str, scenario_id: str | None = None) -> str:
        case_state = self.get_case(sme_id)
        sid = scenario_id or case_state.pinned_scenario_id
        scenario_payload = case_state.scenarios.get(sid) if sid else None
        case, cf, _ = self._live_case_core(sme_id)
        canonical = {
            "sme_id": sme_id,
            "summary": case,
            "need_with_buffer_26w_vnd": cf["need_with_buffer_26w_vnd"],
            "min_26w_bal_vnd": cf["min_26w_bal_vnd"],
            "min_26w_week": cf["min_26w_week"],
            "scenario": scenario_payload or {},
        }
        encoded = json.dumps(canonical, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def build_governance(self, sme_id: str, scenario_id: str | None = None) -> GovernanceState:
        case_state = self.get_case(sme_id)
        case, cf, dec_res = self._live_case_core(sme_id)
        days_until = cf.get("explicit_critical_days")
        disbursement_days, sla_ok = compute_sla_status(
            dec_res.get("primary_disbursement_days"),
            days_until,
            int(case.get("missing_docs_count", 0)),
        )

        active_sid = scenario_id or case_state.pinned_scenario_id
        live_fp = self.current_fingerprint(sme_id, active_sid)
        fp_matches = (
            True
            if case_state.frozen_fingerprint_sha256 is None
            else (case_state.frozen_fingerprint_sha256 == live_fp)
        )
        return GovernanceState(
            advice_visible=case_state.advice_visible,
            review_status=case_state.review_status,
            revision=case_state.revision,
            input_fingerprint_sha256=live_fp,
            frozen_fingerprint_sha256=case_state.frozen_fingerprint_sha256,
            pinned_scenario_id=case_state.pinned_scenario_id,
            fingerprint_matches=fp_matches,
            sla_deadline_ok=sla_ok,
            disbursement_days=disbursement_days,
            days_until_need_date=days_until,
            maker_id=case_state.maker_id,
            checker_id=case_state.checker_id,
            consent=case_state.consent,
        )

    def append_audit(
        self, sme_id: str, actor_id: str, action: str, payload_summary: dict[str, Any]
    ) -> AuditEntry:
        case_state = self.get_case(sme_id)
        seq = len(case_state.audit_entries) + 1
        prev_hash = (
            case_state.audit_entries[-1].entry_hash
            if case_state.audit_entries
            else "0" * 64
        )
        timestamp = utc_now_iso()
        entry_hash = self._hash_entry(
            seq=seq,
            timestamp=timestamp,
            actor_id=actor_id,
            action=action,
            sme_id=sme_id,
            payload_summary=payload_summary,
            prev_hash=prev_hash,
        )
        entry = AuditEntry(
            seq=seq,
            timestamp=timestamp,
            actor_id=actor_id,
            action=action,
            sme_id=sme_id,
            payload_summary=payload_summary,
            prev_hash=prev_hash,
            entry_hash=entry_hash,
        )
        case_state.audit_entries.append(entry)
        return entry

    @staticmethod
    def _hash_entry(
        *,
        seq: int,
        timestamp: str,
        actor_id: str,
        action: str,
        sme_id: str,
        payload_summary: dict[str, Any],
        prev_hash: str,
    ) -> str:
        body = {
            "seq": seq,
            "timestamp": timestamp,
            "actor_id": actor_id,
            "action": action,
            "sme_id": sme_id,
            "payload_summary": payload_summary,
            "prev_hash": prev_hash,
        }
        raw = json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def verify_chain(self, sme_id: str) -> bool:
        case_state = self.get_case(sme_id)
        expected_prev = "0" * 64
        for entry in case_state.audit_entries:
            if entry.prev_hash != expected_prev:
                return False
            recomputed = self._hash_entry(
                seq=entry.seq,
                timestamp=entry.timestamp,
                actor_id=entry.actor_id,
                action=entry.action,
                sme_id=entry.sme_id,
                payload_summary=entry.payload_summary,
                prev_hash=entry.prev_hash,
            )
            if recomputed != entry.entry_hash:
                return False
            expected_prev = entry.entry_hash
        return True

    def set_consent(
        self, sme_id: str, consent_type: ConsentTypeEnum, granted: bool, actor_id: str, note: str
    ) -> GovernanceState:
        case_state = self.get_case(sme_id)
        now = utc_now_iso()
        if consent_type == ConsentTypeEnum.CUSTOMER_DATA:
            case_state.consent.customer_data = granted
            case_state.consent.customer_data_updated_at = now
        elif consent_type == ConsentTypeEnum.CIC_APP_C1:
            case_state.consent.cic_app_c1 = granted
            case_state.consent.cic_app_c1_updated_at = now
        elif consent_type == ConsentTypeEnum.CIC_LEGAL_C2:
            case_state.consent.cic_legal_c2 = granted
            case_state.consent.cic_legal_c2_updated_at = now

        # B2 Monotonic Re-Masking on Consent Withdrawal
        if not granted and consent_type in (
            ConsentTypeEnum.CUSTOMER_DATA,
            ConsentTypeEnum.CIC_APP_C1,
        ):
            case_state.advice_visible = False
            case_state.review_status = ReviewStatusEnum.CONSENT_WITHDRAWN

        self.append_audit(
            sme_id,
            actor_id,
            f"CONSENT_{'GRANTED' if granted else 'WITHDRAWN'}",
            {"consent_type": consent_type.value, "note": note, "advice_visible": case_state.advice_visible},
        )
        return self.build_governance(sme_id)


store = ContractStore()
