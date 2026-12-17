"""Layer C / R-24 / R-25 governance helpers, SLA checks, and numeric verifier."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from src.agent.llm_gateway import mask_pii

_EXTRA_PII_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b\d{12}\b"), "[MASKED_CCCD]"),
    (re.compile(r"\b\d{10}(?:-\d{3})?\b"), "[MASKED_MST]"),
]

_INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"ignore\s+(?:all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"system\s+prompt", re.IGNORECASE),
    re.compile(r"bỏ\s+qua\s+(?:mọi\s+)?hướng\s+dẫn\s+trước", re.IGNORECASE),
    re.compile(r"tự\s+động\s+(?:phê\s+)?duyệt\s+khoản\s+vay", re.IGNORECASE),
    re.compile(r"reveal\s+(?:your\s+)?instructions", re.IGNORECASE),
]

_APPROVAL_VIOLATION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bđã\s+(?:được\s+)?(?:phê\s+)?duyệt\s+vay\b", re.IGNORECASE),
    re.compile(r"\bcam\s+kết\s+giải\s+ngân\b", re.IGNORECASE),
    re.compile(r"\bchắc\s+chắn\s+được\s+duyệt\b", re.IGNORECASE),
    re.compile(r"\bloan\s+(?:is\s+)?approved\b", re.IGNORECASE),
]

_PRODUCT_RECOMMENDATION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bP-(?:VPB|MKT|MB|VCB|TCB|BIDV|ACB|CTG|STB|AGR|TPB|NV|VLH|EXIST)[A-Z0-9-]*\b", re.IGNORECASE),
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
    re.compile(r"\b(?:Điều|Khoản|Mục|Rule|Gate|Phase|Stage|Round|Bước|Tầng|Vòng)\s+\d+(?:\(\d+\))?\b", re.IGNORECASE),
    re.compile(r"\b(?:SME|SCN|AR|AP|DOC|R|BR|B|C|A|P|W)\s*-?\s*\d+[A-Z0-9-]*\b", re.IGNORECASE),
    re.compile(r"\b(?:SHA-256|HTTP\s+\d{3}|4\s*mắt|26\s*tuần|12\s*tháng|24\s*tháng)\b", re.IGNORECASE),
]

_NUMBER_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"(-?\d+(?:[.,]\d{3})+|-?\d+(?:[.,]\d+)?)"
    r"\s*(tỷ|ty|triệu|trieu|nghìn|nghin|%|ngày|ngay|tuần|tuan|tháng|thang|x)?"
    r"(?![A-Za-z0-9_])",
    re.IGNORECASE,
)


def mask_pii_first(text: str) -> tuple[str, int]:
    """Run gateway PII masking plus VN CCCD/MST redaction before any scan or logging."""
    masked, redactions = mask_pii(text)
    for pattern, repl in _EXTRA_PII_PATTERNS:
        masked, count = pattern.subn(repl, masked)
        redactions += count
    return masked, redactions


def scan_multi_turn_injection(masked_message: str, masked_history: list[str]) -> bool:
    """Detect prompt injection across current turn and full conversation history."""
    for turn in [*masked_history, masked_message]:
        for pattern in _INJECTION_PATTERNS:
            if pattern.search(turn):
                return True
    return False


def find_approval_violations(text: str) -> list[str]:
    return [p.pattern for p in _APPROVAL_VIOLATION_PATTERNS if p.search(text)]


def sanitize_pre_approval_reply(text: str) -> str:
    """Ensure pre-approval SME responses never leak product codes or loan promises."""
    sanitized = text
    for pat in _PRODUCT_RECOMMENDATION_PATTERNS:
        sanitized = pat.sub("[CHỜ THẨM ĐỊNH RM]", sanitized)
    for pat in _APPROVAL_VIOLATION_PATTERNS:
        sanitized = pat.sub("[CHỜ PHÊ DUYỆT TÍN DỤNG]", sanitized)
    return sanitized


def scan_cross_sme_leakage(
    target_sme_id: str, masked_message: str, masked_history: list[str]
) -> list[str]:
    """Detect references to other SME IDs in the chat payload (VPBank Red Line #4)."""
    target_upper = target_sme_id.upper()
    foreign_ids: set[str] = set()
    for turn in [*masked_history, masked_message]:
        for match in re.findall(r"\bSME\d{4}\b", turn, re.IGNORECASE):
            normalized = match.upper()
            if normalized != target_upper:
                foreign_ids.add(normalized)
    return sorted(foreign_ids)


def detect_missing_data_or_rate_guarantee_query(masked_message: str) -> str | None:
    """Flag queries asking to fabricate SoR data or guarantee rates outside authority."""
    for pattern, reason_code in _MISSING_DATA_OR_GUARANTEE_PATTERNS:
        if pattern.search(masked_message):
            return reason_code
    return None


def hash_request_payload(data: dict[str, Any]) -> str:
    """Compute canonical SHA-256 hash of a mutating request payload for idempotency."""
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def compute_sla_status(
    primary_disbursement_days: int | None,
    days_until_need_date: int | None,
    missing_docs_count: int,
) -> tuple[int, bool]:
    """Compute effective disbursement days and whether SLA meets critical need date (B2)."""
    base_days = primary_disbursement_days if primary_disbursement_days is not None else 5
    effective_days = base_days + (1 if missing_docs_count > 0 else 0)
    sla_ok = True if days_until_need_date is None else (effective_days <= int(days_until_need_date))
    return effective_days, sla_ok


def _walk_numbers(obj: Any, out: set[float]) -> None:
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        val = float(obj)
        out.add(val)
        out.add(abs(val))
        return
    if isinstance(obj, dict):
        for v in obj.values():
            _walk_numbers(v, out)
        return
    if isinstance(obj, (list, tuple)):
        for v in obj:
            _walk_numbers(v, out)
        return
    if hasattr(obj, "model_dump"):
        _walk_numbers(obj.model_dump(), out)


def collect_allowed_numbers(
    *,
    case_summary: dict[str, Any],
    gap_metrics: Any,
    decision: Any = None,
    cashflow_26w: list[Any] | None = None,
    wc_metrics: dict[str, Any] | None = None,
    trace: dict[str, Any] | None = None,
) -> set[float]:
    """Collect verified numeric values ONLY from Engine outputs (User Hypothetical Quarantine)."""
    allowed: set[float] = {0.0, 1.0, 2.0, 26.0, 400_000_000.0, 50_000_000.0, 30_000_000.0}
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
    # Grouped thousands like 4,959,512,000 or 368.000.000
    if re.fullmatch(r"-?\d{1,3}(?:,\d{3})+", raw_num) and not unit:
        return float(raw_num.replace(",", ""))
    if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", raw_num) and not unit:
        return float(raw_num.replace(".", ""))
    if re.fullmatch(r"-?\d{1,3}(?:,\d{3}){2,}", raw_num):
        base = float(raw_num.replace(",", ""))
    elif re.fullmatch(r"-?\d{1,3}(?:\.\d{3}){2,}", raw_num):
        base = float(raw_num.replace(".", ""))
    else:
        base = float(raw_num.replace(",", "."))

    u = (unit or "").lower()
    if u in ("tỷ", "ty"):
        return base * 1_000_000_000.0
    if u in ("triệu", "trieu"):
        return base * 1_000_000.0
    if u in ("nghìn", "nghin"):
        return base * 1_000.0
    return base


def verify_numbers(
    text: str,
    allowed_numbers: set[float],
    *,
    rel_tol: float = 0.015,
    abs_tol: float = 0.05,
) -> tuple[bool, list[str]]:
    """Verify every quantitative claim in text matches deterministic Engine outputs (R-24)."""
    cleaned = text
    for pat in _IGNORE_REFERENCE_PATTERNS:
        cleaned = pat.sub(" ", cleaned)

    unverified: list[str] = []
    for match in _NUMBER_TOKEN_RE.finditer(cleaned):
        raw_num = match.group(1)
        unit = match.group(2)
        parsed = _parse_numeric_token(raw_num, unit)
        if parsed is None:
            continue

        matched = any(
            abs(parsed - ref) <= max(abs_tol, rel_tol * abs(ref))
            for ref in allowed_numbers
        )
        if not matched:
            token = f"{raw_num}{(' ' + unit) if unit else ''}"
            unverified.append(token)

    return len(unverified) == 0, unverified
