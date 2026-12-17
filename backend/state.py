"""In-memory state, SHA-256 hash-chained audit trail, and B2/B3/B5 guardrails."""

from __future__ import annotations

import hashlib
import json
import re
import threading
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
    RecommendationTypeEnum,
    ReviewStatusEnum,
    RoleEnum,
)
from src.core.cashflow import (
    compute_cashflow_26w,
    compute_working_capital_metrics,
    simulate_what_if_cashflow,
)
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
    "evaluate_case_core",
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


def _scrub_rm_pricing_notes(notes: str) -> str:
    if not notes:
        return notes
    # Match break-even rate clause up to semicolon/newline/EOF (avoid stopping at decimal '.')
    cleaned = re.sub(
        r"\s*mức lãi suất hòa vốn[^;\n]*(?:;|$)",
        "",
        notes,
        flags=re.IGNORECASE,
    ).strip(" ;")
    if not cleaned:
        return "Phương án VPBank thay thế để tham khảo sau khi đã được thẩm định."
    if not cleaned.endswith("."):
        cleaned += "."
    return cleaned


def mask_sme_decision(decision: DecisionPackage) -> DecisionPackage:
    """Strip internal RAROC break-even pricing and RM-only notes from SME responses."""

    def _strip(opt: Any) -> Any:
        if opt is None:
            return None
        return opt.model_copy(
            update={
                "break_even_rate_pct": None,
                "notes": _scrub_rm_pricing_notes(str(opt.notes)),
            }
        )

    return decision.model_copy(
        update={
            "primary_product": _strip(decision.primary_product),
            "secondary_product": _strip(decision.secondary_product),
            "vpbank_alternative": _strip(decision.vpbank_alternative),
            "eligible_products": [_strip(opt) for opt in decision.eligible_products],
            "rejected_products": [_strip(opt) for opt in decision.rejected_products],
        }
    )


def evaluate_case_core(
    sme_id: str,
    *,
    scenario_payload: dict[str, Any] | None = None,
    with_cfar: bool = True,
) -> dict[str, Any]:
    """Run unified deterministic evaluation (optionally under a pinned What-If scenario)."""
    bundle = load_case_bundle(sme_id)
    case = bundle["case"]
    base_cf = compute_cashflow_26w(
        opening_balance_vnd=int(case["tien_kha_dung_vnd"]),
        weekly_rows=bundle["weekly_rows"],
        opex_month_vnd=int(case["chi_phi_van_hanh_thang_vnd"]),
        sme_id=sme_id,
        reference_date=str(case["reference_date"]),
        critical_payment_date=str(case.get("ngay_chi_trong_yeu") or ""),
        with_cfar=with_cfar,
    )
    base_need_vnd = int(base_cf["need_with_buffer_26w_vnd"])
    confirmed_non_credit = False
    eff_bundle = bundle

    if scenario_payload and "adjustments" in scenario_payload:
        adj = scenario_payload["adjustments"]
        cf = simulate_what_if_cashflow(
            bundle,
            ar_delay_weeks=int(adj.get("ar_delay_weeks", 0)),
            revenue_shock_pct=float(adj.get("revenue_shock_pct", 0.0)),
            supplier_extension_days=int(adj.get("supplier_extension_days", 0)),
            owner_equity_vnd=int(adj.get("owner_equity_vnd", 0)),
            invoice_id=adj.get("invoice_id"),
            bill_id=adj.get("bill_id"),
            with_cfar=with_cfar,
        )
        eff_bundle = {
            **bundle,
            "ar_rows": cf.get("adjusted_ar_rows", bundle.get("ar_rows", [])),
            "ap_rows": cf.get("adjusted_ap_rows", bundle.get("ap_rows", [])),
        }
        has_relief = int(adj.get("owner_equity_vnd", 0)) > 0 or int(
            adj.get("supplier_extension_days", 0)
        ) > 0
        confirmed_non_credit = has_relief and base_need_vnd > 0 and cf["need_with_buffer_26w_vnd"] == 0
    else:
        cf = base_cf

    wc = compute_working_capital_metrics(
        case,
        eff_bundle["ar_rows"],
        eff_bundle["ap_rows"],
        eff_bundle.get("bank_inflows_12m_vnd"),
    )
    products = load_products()
    dec_res = evaluate_decision(
        eff_bundle,
        cf,
        wc,
        products,
        confirmed_non_credit_relief=confirmed_non_credit,
        base_need_vnd=base_need_vnd,
    )
    return {
        "bundle": eff_bundle,
        "case": case,
        "cf": cf,
        "wc": wc,
        "products": products,
        "dec_res": dec_res,
        "base_need_vnd": base_need_vnd,
    }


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
    authority_generation: int = 1
    frozen_fingerprint_sha256: str | None = None
    pinned_scenario_id: str | None = None
    maker_id: str | None = None
    prior_maker_ids: set[str] = field(default_factory=set)
    checker_id: str | None = None
    scenarios: dict[str, dict[str, Any]] = field(default_factory=dict)
    audit_entries: list[AuditEntry] = field(default_factory=list)


class ContractStore:
    """Thread-safe in-memory governance & scenario state store."""

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self._cases: dict[str, CaseRuntimeState] = {}
        self._rate_buckets: dict[str, deque[float]] = {}
        self._idempotency_cache: dict[tuple[str, str, str], tuple[str, dict[str, Any]]] = {}
        self.reset()

    def reset(self) -> None:
        with self.lock:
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
        with self.lock:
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
        with self.lock:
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
        """Store normalized response for safe idempotent retries (bounded FIFO cache)."""
        with self.lock:
            if len(self._idempotency_cache) >= 256:
                oldest = next(iter(self._idempotency_cache))
                del self._idempotency_cache[oldest]
            self._idempotency_cache[(scope, sme_id, key)] = (payload_hash, response_dict)

    def invalidate_idempotency(self, sme_id: str) -> None:
        with self.lock:
            for k in [k for k in self._idempotency_cache if k[1] == sme_id]:
                del self._idempotency_cache[k]

    def get_case(self, sme_id: str) -> CaseRuntimeState:
        with self.lock:
            if sme_id not in self._cases:
                if not case_exists(sme_id):
                    raise KeyError(sme_id)
                self._cases[sme_id] = CaseRuntimeState()
            return self._cases[sme_id]

    @staticmethod
    def _compute_fingerprint_from_eval(
        sme_id: str, eval_res: dict[str, Any], scenario_payload: dict[str, Any] | None
    ) -> str:
        cf = eval_res["cf"]
        dec = eval_res["dec_res"]["decision"]
        bundle = eval_res["bundle"]
        products_sig = [
            (
                p["ma_san_pham"],
                p["lai_suat_nam_toi_thieu"],
                p["lai_suat_nam_toi_da"],
                p["phi_khoan_vay_pct"],
                p["han_muc_toi_da_vnd"],
                p["so_ngay_giai_ngan"],
                p["ky_han_toi_da_ngay"],
                p["ty_le_ung_truoc"],
            )
            for p in eval_res["products"]
        ]
        ar_sig = [
            (str(r.get("invoice_id", "")), str(r.get("ngay_thu_du_kien", "")), int(r.get("con_lai_vnd", 0)))
            for r in bundle.get("ar_rows", [])
        ]
        ap_sig = [
            (str(r.get("bill_id", "")), str(r.get("han_thanh_toan", "")), int(r.get("con_lai_vnd", 0)))
            for r in bundle.get("ap_rows", [])
        ]
        docs_sig = [
            (str(d.get("ma_ho_so", "")), str(d.get("trang_thai", "")))
            for d in bundle.get("credit_file_items", [])
        ]
        canonical = {
            "sme_id": sme_id,
            "summary": eval_res["case"],
            "weekly_rows": bundle["weekly_rows"],
            "ar_sig": ar_sig,
            "ap_sig": ap_sig,
            "docs_sig": docs_sig,
            "products_sig": products_sig,
            "need_with_buffer_26w_vnd": cf["need_with_buffer_26w_vnd"],
            "min_26w_bal_vnd": cf["min_26w_bal_vnd"],
            "min_26w_week": cf["min_26w_week"],
            "recommendation_type": dec.recommendation_type.value,
            "primary_id": dec.primary_product.product_id if dec.primary_product else None,
            "primary_limit": dec.primary_product.recommended_limit_vnd if dec.primary_product else 0,
            "secondary_id": dec.secondary_product.product_id if dec.secondary_product else None,
            "r19b_flag": dec.r19b_flag,
            "scenario": scenario_payload or {},
        }
        encoded = json.dumps(canonical, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def current_fingerprint(self, sme_id: str, scenario_id: str | None = None) -> str:
        with self.lock:
            case_state = self.get_case(sme_id)
            sid = scenario_id or case_state.pinned_scenario_id
            scenario_payload = case_state.scenarios.get(sid) if sid else None
            eval_res = evaluate_case_core(
                sme_id, scenario_payload=scenario_payload, with_cfar=False
            )
            return self._compute_fingerprint_from_eval(sme_id, eval_res, scenario_payload)

    def build_governance(
        self,
        sme_id: str,
        scenario_id: str | None = None,
        *,
        review_date: str | None = None,
    ) -> GovernanceState:
        with self.lock:
            case_state = self.get_case(sme_id)
            active_sid = scenario_id or case_state.pinned_scenario_id
            scenario_payload = case_state.scenarios.get(active_sid) if active_sid else None
            eval_res = evaluate_case_core(
                sme_id, scenario_payload=scenario_payload, with_cfar=False
            )
            case = eval_res["case"]
            cf = eval_res["cf"]
            dec_res = eval_res["dec_res"]
            rec_type = dec_res["decision"].recommendation_type
            is_borrowing = rec_type in (
                RecommendationTypeEnum.FINANCE,
                RecommendationTypeEnum.USE_EXISTING_LIMIT,
                RecommendationTypeEnum.PARTIAL_PLUS_OWNER,
            )

            days_until = cf.get("days_until_need_date")
            disbursement_days, sla_ok = compute_sla_status(
                dec_res.get("primary_disbursement_days"),
                days_until,
                int(case.get("missing_docs_count", 0)),
                secondary_disbursement_days=dec_res.get("secondary_disbursement_days"),
                need_date_str=cf.get("need_date"),
                review_date_str=review_date or str(case.get("reference_date") or ""),
                is_borrowing=is_borrowing,
            )

            live_fp = self._compute_fingerprint_from_eval(sme_id, eval_res, scenario_payload)
            fp_matches = (
                True
                if case_state.frozen_fingerprint_sha256 is None
                else (case_state.frozen_fingerprint_sha256 == live_fp)
            )
            effective_advice_visible = bool(
                case_state.advice_visible
                and fp_matches
                and case_state.consent.customer_data
                and case_state.consent.cic_app_c1
            )
            return GovernanceState(
                advice_visible=effective_advice_visible,
                review_status=case_state.review_status,
                revision=case_state.revision,
                authority_generation=case_state.authority_generation,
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
        with self.lock:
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
        with self.lock:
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
        with self.lock:
            case_state = self.get_case(sme_id)
            now = utc_now_iso()
            masked_note, _ = mask_pii_first(note)
            if consent_type == ConsentTypeEnum.CUSTOMER_DATA:
                case_state.consent.customer_data = granted
                case_state.consent.customer_data_updated_at = now
            elif consent_type == ConsentTypeEnum.CIC_APP_C1:
                case_state.consent.cic_app_c1 = granted
                case_state.consent.cic_app_c1_updated_at = now
            elif consent_type == ConsentTypeEnum.CIC_LEGAL_C2:
                case_state.consent.cic_legal_c2 = granted
                case_state.consent.cic_legal_c2_updated_at = now

            # B2 Monotonic Re-Masking on Consent Withdrawal (UC-11)
            if not granted and consent_type in (
                ConsentTypeEnum.CUSTOMER_DATA,
                ConsentTypeEnum.CIC_APP_C1,
            ):
                case_state.advice_visible = False
                case_state.authority_generation += 1
                case_state.review_status = ReviewStatusEnum.CONSENT_WITHDRAWN
                self.invalidate_idempotency(sme_id)

            self.append_audit(
                sme_id,
                actor_id,
                f"CONSENT_{'GRANTED' if granted else 'WITHDRAWN'}",
                {
                    "consent_type": consent_type.value,
                    "note": masked_note,
                    "advice_visible": case_state.advice_visible,
                },
            )
            return self.build_governance(sme_id)


store = ContractStore()
