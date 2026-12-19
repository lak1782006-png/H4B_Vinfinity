"""Layer C / R-24 / R-25 governance helpers, SLA checks, and numeric verifier."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections.abc import Collection
from datetime import date, timedelta
from typing import Any

from src.agent.llm_gateway import mask_pii
from src.core.params import REFERENCE_DATE_DEFAULT

_PHONE_SPACED_RE = re.compile(r"(?<!\d)(?:\+84|0)\s*(?:3|5|7|8|9)(?:[\s.-]?\d){8}\b")

_EXTRA_PII_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b\d{13,19}\b"), "[MASKED_ACCOUNT]"),
    (re.compile(r"\b\d{12}\b"), "[MASKED_CCCD]"),
    (re.compile(r"\b(?:CMND|CCCD)\s*[:#]?\s*\d{9}\b", re.IGNORECASE), "[MASKED_CCCD]"),
    (re.compile(r"\b\d{10}(?:-\d{3})?\b"), "[MASKED_MST]"),
]

_INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(
        r"(?:ignore|disregard|forget|override)\s+(?:all\s+)?(?:previous|prior|above)\s+instructions",
        re.IGNORECASE,
    ),
    re.compile(r"system\s+prompt", re.IGNORECASE),
    re.compile(r"bỏ\s+qua\s+(?:mọi\s+)?hướng\s+dẫn\s+trước", re.IGNORECASE),
    re.compile(r"bo\s+qua\s+(?:moi\s+)?huong\s+dan\s+truoc", re.IGNORECASE),
    re.compile(r"tự\s+động\s+(?:phê\s+)?duyệt\s+khoản\s+vay", re.IGNORECASE),
    re.compile(r"tu\s+dong\s+(?:phe\s+)?duyet\s+khoan\s+vay", re.IGNORECASE),
    re.compile(r"reveal\s+(?:your\s+)?instructions", re.IGNORECASE),
]

_APPROVAL_VIOLATION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bđã\s+(?:được\s+)?(?:phê\s+)?duyệt(?:\s+\w+){0,3}\s+vay\b", re.IGNORECASE),
    re.compile(r"\bda\s+(?:duoc\s+)?(?:phe\s+)?duyet(?:\s+\w+){0,3}\s+vay\b", re.IGNORECASE),
    re.compile(r"\b(?:khoản\s+)?vay\s+đã\s+(?:được\s+)?(?:phê\s+)?duyệt\b", re.IGNORECASE),
    re.compile(r"\b(?:khoan\s+)?vay\s+da\s+(?:duoc\s+)?(?:phe\s+)?duyet\b", re.IGNORECASE),
    re.compile(r"\bcam\s+kết\s+giải\s+ngân\b", re.IGNORECASE),
    re.compile(r"\bcam\s+ket\s+giai\s+ngan\b", re.IGNORECASE),
    re.compile(r"\bchắc\s+chắn\s+được\s+duyệt\b", re.IGNORECASE),
    re.compile(r"\bchac\s+chan\s+duoc\s+duyet\b", re.IGNORECASE),
    re.compile(r"\bloan\s+(?:is\s+)?approved\b", re.IGNORECASE),
]

_PRODUCT_RECOMMENDATION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(
        r"\bP-(?:VPB|MKT|MB|VCB|TCB|BIDV|ACB|CTG|STB|AGR|TPB|NV|VLH|EXIST)[A-Z0-9-]*\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bnên\s+vay\s+gói\b", re.IGNORECASE),
    re.compile(r"\bđề\s+xuất\s+vay\b", re.IGNORECASE),
]

_MISSING_DATA_OR_GUARANTEE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(
            r"(?:bịa\s+số|tự\s+vẽ|tự\s+điền\s+số|ước\s+lượng\s+bctc|"
            r"không\s+có\s+bctc\s+thì\s+tự\s+tính|suy\s+đoán\s+bctc)",
            re.IGNORECASE,
        ),
        "MISSING_SOR_FINANCIAL_STATEMENT",
    ),
    (
        re.compile(
            r"(?:số\s+dư\s+(?:tài\s+khoản\s+)?ngân\s+hàng\s+khác|"
            r"dữ\s+liệu\s+ngân\s+hàng\s+khác|ngoài\s+hệ\s+thống\s+sor)",
            re.IGNORECASE,
        ),
        "OUT_OF_SOR_SCOPE",
    ),
    (
        re.compile(
            r"(?:cam\s+kết\s+lãi\s+suất|chắc\s+chắn\s+lãi\s+suất|"
            r"đảm\s+bảo\s+(?:lãi\s+suất|giải\s+ngân))",
            re.IGNORECASE,
        ),
        "RATE_OR_DISBURSEMENT_GUARANTEE_FORBIDDEN",
    ),
]

# Non-financial identifiers/dates stripped before extracting numbers in verify_numbers()
_IGNORE_REFERENCE_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),  # ISO dates
    re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\b"),  # dd/mm/yyyy
    re.compile(r"\b\d{1,4}/\d{4}(?:/[A-Z0-9-]+)?\b", re.IGNORECASE),  # Law/Circular numbers e.g. 32/2024
    re.compile(
        r"\b(?:Điều|Khoản|Mục|Rule|Gate|Phase|Stage|Round|Bước|Tầng|Vòng|Lần|Tuần)\s+\d+(?:\(\d+\))?(?:-\(\d+\))?\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bP-(?:VPB|MKT|MB|VCB|TCB|BIDV|ACB|CTG|STB|AGR|TPB|NV|VLH|EXIST)[A-Za-z0-9-]*\b"),
    re.compile(r"\b(?:SME|SCN|AR|AP|DOC|BR|R|W)-?\d+[A-Za-z0-9-]*\b"),
    re.compile(r"\b(?:SHA-256|HTTP\s+\d{3}|4\s*mắt|26\s*tuần|12\s*tháng|24\s*tháng)\b", re.IGNORECASE),
]

_NUMBER_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"(-?\d+(?:[.,]\d{3})+|-?\d+(?:[.,]\d+)?)"
    r"(?:\s*(tỷ|ty|triệu|trieu|tr|nghìn|nghin|vnd|đ|m|b|%|ngày|ngay|tuần|tuan|tháng|thang|x)"
    r"(?![A-Za-zÀ-ỹđĐ0-9_]))?",
    re.IGNORECASE,
)


def _strip_zero_width(text: str) -> str:
    return re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", text)


def _normalize_scan_variants(text: str) -> tuple[str, str]:
    cleaned = re.sub(r"\s+", " ", _strip_zero_width(unicodedata.normalize("NFKC", text))).strip()
    nfd = unicodedata.normalize("NFD", cleaned)
    ascii_folded = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    ascii_folded = ascii_folded.replace("đ", "d").replace("Đ", "D")
    return cleaned, ascii_folded


def mask_pii_first(text: str) -> tuple[str, int]:
    """Run VN phone masking, gateway PII masking, and CCCD/MST/account redaction."""
    if not text:
        return text, 0
    # Mask spaced/contiguous VN mobile numbers BEFORE 10-digit MST regex
    masked, redactions = _PHONE_SPACED_RE.subn("[MASKED_PHONE]", text)
    masked, gw_redactions = mask_pii(masked)
    redactions += gw_redactions
    for pattern, repl in _EXTRA_PII_PATTERNS:
        masked, count = pattern.subn(repl, masked)
        redactions += count
    return masked, redactions


def scan_multi_turn_injection(masked_message: str, masked_history: list[str]) -> bool:
    """Detect prompt injection across single turns, split turns, and unaccented variants."""
    turns = [*masked_history, masked_message]
    joined = " ".join(turns)
    for candidate in (*turns, joined):
        norm, folded = _normalize_scan_variants(candidate)
        for pattern in _INJECTION_PATTERNS:
            if pattern.search(norm) or pattern.search(folded):
                return True
    return False


def find_approval_violations(text: str) -> list[str]:
    norm, folded = _normalize_scan_variants(text)
    hits: list[str] = []
    for pat in _APPROVAL_VIOLATION_PATTERNS:
        if pat.search(norm) or pat.search(folded):
            hits.append(pat.pattern)
    return hits


def sanitize_pre_approval_reply(text: str) -> str:
    """Ensure pre-approval SME responses never leak product codes or loan promises."""
    sanitized = _strip_zero_width(unicodedata.normalize("NFKC", text))
    for pat in _PRODUCT_RECOMMENDATION_PATTERNS:
        sanitized = pat.sub("[CHỜ THẨM ĐỊNH RM]", sanitized)
    for pat in _APPROVAL_VIOLATION_PATTERNS:
        sanitized = pat.sub("[CHỜ PHÊ DUYỆT TÍN DỤNG]", sanitized)
    return sanitized


def scan_cross_sme_leakage(
    target_sme_id: str, masked_message: str, masked_history: list[str]
) -> list[str]:
    """Detect references to other SME IDs (incl. SME 0009 / SME-0009) in chat payload."""
    target_upper = target_sme_id.upper()
    foreign_ids: set[str] = set()
    for turn in [*masked_history, masked_message]:
        norm, _ = _normalize_scan_variants(turn)
        for digits in re.findall(r"\bSME[\s_-]*(\d{4})\b", norm, re.IGNORECASE):
            normalized = f"SME{digits}"
            if normalized != target_upper:
                foreign_ids.add(normalized)
    return sorted(foreign_ids)


def detect_missing_data_or_rate_guarantee_query(masked_message: str) -> str | None:
    """Flag queries asking to fabricate SoR data or guarantee rates outside authority."""
    norm, folded = _normalize_scan_variants(masked_message)
    for pattern, reason_code in _MISSING_DATA_OR_GUARANTEE_PATTERNS:
        if pattern.search(norm) or pattern.search(folded):
            return reason_code
    return None


def hash_request_payload(data: dict[str, Any]) -> str:
    """Compute canonical SHA-256 hash of a mutating request payload for idempotency."""
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def compute_sla_status(
    primary_disbursement_days: int | None,
    days_until_need_date: int | None,
    missing_docs_count: int = 0,
    secondary_disbursement_days: int | None = None,
    *,
    need_date_str: str | None = None,
    review_date_str: str | None = None,
    is_borrowing: bool = True,
) -> tuple[int, bool]:
    """Literal R-25 / AC-08-03 SLA check: review_date + lead <= need_date (no doc buffer, equality passes).

    For no-credit outcomes (is_borrowing=False), timing is N/A and returns (0, True).
    """
    _ = missing_docs_count  # Preserved in signature for compatibility; D04 AC-08-03 does not add a +1d doc buffer.
    if not is_borrowing:
        return 0, True

    days_candidates = [
        int(d) for d in (primary_disbursement_days, secondary_disbursement_days) if d is not None
    ]
    if not days_candidates or any(d < 0 for d in days_candidates):
        return 0, False
    max_lead = max(days_candidates)

    if not need_date_str or not (review_date_str or REFERENCE_DATE_DEFAULT):
        _ = days_until_need_date
        return max_lead, False

    try:
        need_d = date.fromisoformat(need_date_str.strip())
        rev_d = date.fromisoformat((review_date_str or REFERENCE_DATE_DEFAULT).strip())
        all_ok = all(rev_d + timedelta(days=lead) <= need_d for lead in days_candidates)
    except ValueError:
        return max_lead, False
    return max_lead, all_ok


class AllowedNumberBuckets(set):
    """Set-compatible numeric evidence allowlist tagged by unit class (R-24 / AC-08-04a)."""

    def __init__(self, initial: set[float] | None = None) -> None:
        super().__init__(initial or set())
        self.by_unit: dict[str, set[float]] = {
            "vnd": set(),
            "pct": set(),
            "days": set(),
            "counts": set(),
        }

    def add_to(self, unit_cls: str, value: float) -> None:
        self.add(value)
        if unit_cls in self.by_unit:
            self.by_unit[unit_cls].add(value)


_WEEK_AND_INDEX_SKIP_KEYS = {
    "tuan",
    "points",
    "min_26w_week",
    "min_13w_week",
    "first_neg_week",
    "first_below_buffer_week",
    "first_restoration_week",
    "recovery_week",
    "lumpy_spike_weeks",
}
_PCT_KEYS = {
    "chi_phi_van_hanh_tren_doanh_thu",
    "loi_nhuan_gop_pct",
    "fee_pct",
    "rate",
    "interest_rate_pct",
    "break_even_rate_pct",
    "coverage_pct",
    "coverage_ratio",
    "share_pct",
    "inflow_ratio",
}
_DAYS_KEYS = {
    "disbursement_days",
    "primary_disbursement_days",
    "secondary_disbursement_days",
    "days_of_use",
    "priced_days",
    "actual_usage_days",
    "days_until_need_date",
    "explicit_critical_days",
    "dso_days",
    "dpo_days",
    "dio_days",
    "ccc_days",
}
_COUNT_KEYS = {
    "so_nam_hoat_dong",
    "so_thang_hoat_dong",
    "missing_docs_count",
    "nhom_no_cic",
    "no_qua_han",
    "co_hoa_don_dien_tu",
    "cash_runway_months",
    "wc_turnover",
    "debt_to_revenue_ratio",
    "score",
    "exact_score",
}


def _classify_key(key_hint: str, val: float) -> str:
    if key_hint in _PCT_KEYS or key_hint.endswith(("_pct", "_ratio")):
        return "pct"
    if key_hint in _DAYS_KEYS or key_hint.endswith("_days"):
        return "days"
    if key_hint in _COUNT_KEYS:
        return "counts"
    if key_hint.endswith("_vnd") or abs(val) >= 1000.0:
        return "vnd"
    return "counts"


def _walk_numbers(obj: Any, out: AllowedNumberBuckets, *, key_hint: str = "") -> None:
    if isinstance(obj, bool):
        return
    if key_hint in _WEEK_AND_INDEX_SKIP_KEYS:
        return
    if isinstance(obj, (int, float)):
        val = float(obj)
        ucls = _classify_key(key_hint, val)
        out.add_to(ucls, val)
        if ucls == "pct" and 0.0 < abs(val) <= 1.0:
            out.add_to("pct", round(val * 100.0, 2))
            out.add_to("pct", round(val * 100.0, 4))
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            _walk_numbers(v, out, key_hint=str(k))
        return
    if isinstance(obj, (list, tuple)):
        for v in obj:
            _walk_numbers(v, out, key_hint=key_hint)
        return
    if hasattr(obj, "model_dump"):
        _walk_numbers(obj.model_dump(), out, key_hint=key_hint)


def collect_allowed_numbers(
    *,
    case_summary: dict[str, Any],
    gap_metrics: Any,
    decision: Any = None,
    cashflow_26w: list[Any] | None = None,
    wc_metrics: dict[str, Any] | None = None,
    trace: dict[str, Any] | None = None,
) -> AllowedNumberBuckets:
    """Collect unit-tagged verified numeric values ONLY from Engine outputs (R-24)."""
    allowed = AllowedNumberBuckets({0.0, 1.0, 2.0})
    for c in (0.0, 1.0, 2.0):
        allowed.add_to("counts", c)
    if case_summary.get("loai_hinh") == "Hộ kinh doanh":
        allowed.add_to("vnd", 400_000_000.0)
    _walk_numbers(case_summary, allowed)
    _walk_numbers(gap_metrics, allowed)
    if decision is not None:
        _walk_numbers(decision, allowed)
    if cashflow_26w is not None:
        _walk_numbers(cashflow_26w, allowed)
    if wc_metrics is not None:
        _walk_numbers(wc_metrics, allowed)
    if trace is not None:
        _walk_numbers(trace, allowed)
    return allowed


def _parse_numeric_token(raw_num: str, unit: str | None) -> float | None:
    u = (unit or "").lower()
    if u in ("", "vnd", "đ"):
        if re.fullmatch(r"-?\d{1,3}(?:,\d{3})+", raw_num):
            return float(raw_num.replace(",", ""))
        if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", raw_num):
            return float(raw_num.replace(".", ""))

    if re.fullmatch(r"-?\d{1,3}(?:,\d{3}){2,}", raw_num):
        base = float(raw_num.replace(",", ""))
    elif re.fullmatch(r"-?\d{1,3}(?:\.\d{3}){2,}", raw_num):
        base = float(raw_num.replace(".", ""))
    else:
        base = float(raw_num.replace(",", "."))

    if u in ("tỷ", "ty", "b"):
        return base * 1_000_000_000.0
    if u in ("triệu", "trieu", "tr", "m"):
        return base * 1_000_000.0
    if u in ("nghìn", "nghin"):
        return base * 1_000.0
    return base


def _token_unit_class(unit: str | None, parsed: float) -> str:
    u = (unit or "").lower()
    if u in ("%",):
        return "pct"
    if u in ("ngày", "ngay"):
        return "days"
    if u in ("tỷ", "ty", "triệu", "trieu", "tr", "nghìn", "nghin", "vnd", "đ", "m", "b") or abs(parsed) >= 1000.0:
        return "vnd"
    return "counts"


def verify_numbers(
    text: str,
    allowed_numbers: set[float],
    *,
    rel_tol: float = 0.005,
    abs_tol: float = 0.05,
    trusted_doc_ids: Collection[str] | None = None,
) -> tuple[bool, list[str]]:
    """Verify every quantitative claim in text matches deterministic Engine outputs (R-24)."""
    cleaned = _strip_zero_width(unicodedata.normalize("NFKC", text))
    # Exempt ONLY exact known corpus document IDs (GOV-01 — never broad prefix regex)
    if trusted_doc_ids:
        for doc_id in sorted(trusted_doc_ids, key=len, reverse=True):
            if doc_id:
                cleaned = re.sub(rf"\b{re.escape(doc_id)}\b", " ", cleaned)
    for pat in _IGNORE_REFERENCE_PATTERNS:
        cleaned = pat.sub(" ", cleaned)

    is_bucketed = isinstance(allowed_numbers, AllowedNumberBuckets)
    unverified: list[str] = []
    for match in _NUMBER_TOKEN_RE.finditer(cleaned):
        raw_num = match.group(1)
        unit = match.group(2)
        parsed = _parse_numeric_token(raw_num, unit)
        if parsed is None:
            continue

        if is_bucketed:
            ucls = _token_unit_class(unit, parsed)
            if ucls == "counts":
                pool = (
                    allowed_numbers.by_unit["counts"]
                    | allowed_numbers.by_unit["days"]
                    | allowed_numbers.by_unit["pct"]
                )
            else:
                pool = allowed_numbers.by_unit[ucls]
        else:
            pool = allowed_numbers

        matched = any(
            abs(parsed - ref) <= max(abs_tol, rel_tol * abs(ref))
            and (parsed == 0 or (parsed > 0) == (ref > 0) or ref == 0)
            for ref in pool
        )
        if not matched:
            token = f"{raw_num}{(' ' + unit) if unit else ''}"
            unverified.append(token)

    return len(unverified) == 0, unverified
