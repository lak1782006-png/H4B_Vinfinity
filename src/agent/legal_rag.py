"""Versioned Legal RAG loader and deterministic retrieval over `knowledge/legal_corpus.json`.

Implements the project trade-off of Versioned Legal RAG instead of LLM fine-tuning
for Vietnamese banking & privacy regulations, with effective-date filtering,
corpus-version cache invalidation, and exact `doc_id` export for `verify_numbers()`.
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any

from backend.schemas import LegalCitation
from src.core.params import REFERENCE_DATE_DEFAULT

ROOT = Path(__file__).resolve().parent.parent.parent
CORPUS_PATH = ROOT / "knowledge" / "legal_corpus.json"

_CORPUS_CACHE: tuple[int, int, dict[str, Any]] | None = None


def _normalize_text(text: str) -> tuple[str, str]:
    cleaned = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text or "")).strip().lower()
    nfd = unicodedata.normalize("NFD", cleaned)
    folded = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    folded = folded.replace("đ", "d")
    return cleaned, folded


def load_legal_corpus_meta() -> dict[str, Any]:
    """Load and cache the full versioned corpus document, invalidated on file change."""
    global _CORPUS_CACHE
    stat = CORPUS_PATH.stat()
    sig = (stat.st_mtime_ns, stat.st_size)
    if _CORPUS_CACHE is not None and _CORPUS_CACHE[:2] == sig:
        return _CORPUS_CACHE[2]
    raw = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not isinstance(raw.get("provisions"), list):
        raise TypeError("Invalid knowledge/legal_corpus.json schema.")
    _CORPUS_CACHE = (sig[0], sig[1], raw)
    return raw


def _is_effective(item: dict[str, Any], as_of_date: str | None) -> bool:
    if not as_of_date:
        return True
    try:
        ref_d = date.fromisoformat(as_of_date.strip())
    except ValueError:
        return True
    eff_from = str(item.get("effective_from") or item.get("effective_date") or "").strip()
    eff_to = item.get("effective_to")
    if eff_from:
        try:
            if ref_d < date.fromisoformat(eff_from):
                return False
        except ValueError:
            pass
    if eff_to:
        try:
            if ref_d > date.fromisoformat(str(eff_to).strip()):
                return False
        except ValueError:
            pass
    return True


def load_legal_corpus(*, as_of_date: str | None = None) -> list[dict[str, Any]]:
    """Return cached list of legal provision dictionaries (optionally filtered by date)."""
    provisions = list(load_legal_corpus_meta()["provisions"])
    if as_of_date is None:
        return provisions
    return [p for p in provisions if _is_effective(p, as_of_date)]


def get_known_doc_ids() -> frozenset[str]:
    """Return exact set of trusted `doc_id` strings in the versioned corpus."""
    return frozenset(str(p["doc_id"]) for p in load_legal_corpus() if p.get("doc_id"))


def _to_citation(item: dict[str, Any]) -> LegalCitation:
    return LegalCitation(
        doc_id=str(item["doc_id"]),
        title=str(item["title"]),
        article=str(item["article"]),
        effective_date=str(item["effective_date"]),
        excerpt=str(item["excerpt"]),
    )


def query_legal_rag(
    query: str,
    *,
    context_tags: list[str] | None = None,
    as_of_date: str | None = REFERENCE_DATE_DEFAULT,
    top_k: int = 3,
) -> list[LegalCitation]:
    """Retrieve top-k effective legal provisions using deterministic Vietnamese scoring."""
    provisions = load_legal_corpus(as_of_date=as_of_date)
    if top_k <= 0 or not provisions:
        return []

    q_norm, q_fold = _normalize_text(query)
    q_tokens = {tok for tok in re.findall(r"[a-z0-9_]+", q_fold) if len(tok) >= 2}
    ctx_tags = {t.strip().lower() for t in (context_tags or []) if t.strip()}

    scored: list[tuple[int, int, dict[str, Any]]] = []
    for idx, item in enumerate(provisions):
        score = 0
        tags = {str(t).lower() for t in item.get("tags", [])}
        score += len(tags & ctx_tags) * 5

        doc_id_norm, doc_id_fold = _normalize_text(str(item.get("doc_id", "")))
        if doc_id_norm and (doc_id_norm in q_norm or doc_id_fold in q_fold):
            score += 10

        for kw in item.get("keywords", []):
            kw_norm, kw_fold = _normalize_text(str(kw))
            if not kw_norm:
                continue
            if kw_norm in q_norm:
                score += 6 if " " in kw_norm else 4
            elif kw_fold in q_fold:
                score += 5 if " " in kw_fold else 3

        title_fold = _normalize_text(
            f"{item.get('title', '')} {item.get('article', '')} {item.get('excerpt', '')}"
        )[1]
        for tok in q_tokens:
            if tok in title_fold:
                score += 1

        if "default_core" in tags and score == 0:
            score = 1

        scored.append((score, -idx, item))

    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    selected = [item for sc, _, item in scored[:top_k] if sc > 0]
    if not selected:
        selected = provisions[:top_k]
    return [_to_citation(item) for item in selected]


def select_case_citations(
    case_summary: dict[str, Any],
    decision: Any | None = None,
    *,
    pre_approval_sme: bool = False,
    as_of_date: str | None = None,
    top_k: int = 4,
) -> list[LegalCitation]:
    """Select accurate effective case-specific legal citations for reports and chat fallback."""
    eff_date = as_of_date or str(case_summary.get("reference_date") or REFERENCE_DATE_DEFAULT)
    provisions = load_legal_corpus(as_of_date=eff_date)
    by_id = {str(p["doc_id"]): p for p in provisions}

    tags: list[str] = ["default_core"]
    if pre_approval_sme:
        tags.extend(["privacy", "consent", "maker_checker"])

    loai_hinh = str(case_summary.get("loai_hinh") or "")
    if loai_hinh in ("Hộ kinh doanh", "HKD"):
        tags.extend(["hkd", "small_loan", "e_invoice", "circular_29"])

    cic_group = int(case_summary.get("nhom_no_cic") or 0)
    if cic_group >= 2 or int(case_summary.get("no_qua_han") or 0) > 0:
        tags.append("cic")

    rec_type = ""
    if decision is not None:
        raw_rec = getattr(decision, "recommendation_type", None)
        rec_type = raw_rec.value if hasattr(raw_rec, "value") else str(raw_rec or "")
    if rec_type == "DO_NOT_BORROW_STRUCTURAL":
        tags.append("structural_loss")
    elif rec_type in ("FINANCE", "PARTIAL_PLUS_OWNER", "USE_EXISTING_LIMIT"):
        tags.extend(["working_capital", "use_of_funds"])
    if not pre_approval_sme:
        tags.append("consent")

    ordered_ids: list[str] = ["LAW-32-2024-ART102-1"]
    if pre_approval_sme:
        ordered_ids.extend(["LAW-91-2025-ART9-10", "LAW-32-2024-ART13", "LAW-32-2024-ART102-4"])
    else:
        if loai_hinh in ("Hộ kinh doanh", "HKD"):
            ordered_ids.extend(["CIR-29-2026-ART2", "DEC-254-2026-EINV"])
        elif cic_group >= 2:
            ordered_ids.extend(["CIR-31-2024-ART8-10", "CIR-39-2016-ART7-9"])
        else:
            ordered_ids.extend(["CIR-39-2016-ART7-9", "CIR-31-2024-ART8-10"])
        ordered_ids.extend(["LAW-91-2025-ART9-10", "LAW-32-2024-ART102-4", "VPB-GOV-REDLINES"])

    seen: set[str] = set()
    citations: list[LegalCitation] = []
    for doc_id in ordered_ids:
        if doc_id in by_id and doc_id not in seen:
            seen.add(doc_id)
            citations.append(_to_citation(by_id[doc_id]))
            if len(citations) >= top_k:
                break

    if len(citations) < top_k:
        for item in query_legal_rag("", context_tags=tags, as_of_date=eff_date, top_k=top_k):
            if item.doc_id not in seen:
                seen.add(item.doc_id)
                citations.append(item)
                if len(citations) >= top_k:
                    break
    return citations
