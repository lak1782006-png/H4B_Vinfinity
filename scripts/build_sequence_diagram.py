"""Build Deliverable #6: Sequence Diagram (pure programmatic SVG, PNG, and Mermaid .mmd).

Zero external network/CDN dependencies. Covers the 4 core runtime flows matching exact
function/endpoint names in the CashCompass codebase:
1. Analyze (`GET /api/v1/cases/{sme_id}/analyze`)
2. What-If & Call-Note (`POST /what-if`, `POST /call-note`)
3. Chat — Advisory Agent + Legal & Compliance Critic (`POST /chat`)
4. Maker–Checker & Report (`POST /review/submit`, `POST /review/decide`, `GET /report`)
"""

from __future__ import annotations

import html
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "deliverables" / "06_Sequence_Diagram"
OUT_SVG = OUT_DIR / "VINfinity_Sequence Diagram.svg"
OUT_PNG = OUT_DIR / "VINfinity_Sequence Diagram.png"
OUT_MMD = OUT_DIR / "VINfinity_Sequence Diagram.mmd"
TMP_HTML = ROOT / "logs" / "sequence_diagram.html"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

# Participants: (id, display_line1, display_line2, fill, stroke)
PARTICIPANTS: list[tuple[str, str, str, str, str]] = [
    ("ui", "RM / SME", "(Web UI)", "#063729", "#063729"),
    ("api", "FastAPI", "backend/main.py", "#0A4F3B", "#063729"),
    ("core", "Core Engine", "src/core/*", "#009B4D", "#007A3D"),
    ("ml", "ML Cold-Start", "src/ml/* (D-13)", "#C99A2E", "#8A6512"),
    ("agent", "Orchestrator", "+ 8 Read-Only Tools", "#1D5FA7", "#144375"),
    ("gw", "LLMGateway", "Gemini→OpenAI→Det.", "#355C7D", "#233E54"),
    ("rag", "Legal RAG", "legal_corpus.json", "#6C5B7B", "#4A3D56"),
    ("store", "Store & Audit", "SHA-256 Chain", "#8E3B46", "#64262E"),
    ("checker", "Credit Checker", "(Independent)", "#C8102E", "#8F0B20"),
]

# Step tuple: (kind, src, dst, label)
# kind in {"section", "sync", "return", "note", "alt"}
SECTIONS: list[tuple[str, str, list[tuple[str, str, str, str]]]] = [
    (
        "1. Analyze — Phân tích dòng tiền 26 tuần & Firewall tiền phê duyệt",
        "#EEF6F2",
        [
            ("sync", "ui", "api", "GET /api/v1/cases/{sme_id}/analyze?role=&scenario_id="),
            ("note", "api", "api", "_enforce_sme_actor_isolation (O-12 simulated header; mismatch/blank → HTTP 403)"),
            ("sync", "api", "core", "evaluate_case_core(): B(k), Phụ lục A, R-18 MILP, CFaR, R-19/R-19b"),
            ("return", "core", "api", "cf, wc, decision (7 outcomes + r19b_flag)"),
            ("sync", "api", "ml", "compute_ml_signals() [P0 read-only, <1ms warm]"),
            ("return", "ml", "api", "seasonal_overlay, health_score (0–100), anomaly_detector"),
            ("sync", "api", "store", "build_governance(): fingerprint SHA-256, SLA AC-08-03, consent"),
            ("return", "store", "api", "GovernanceState (advice_visible, fingerprint_matches)"),
            ("alt", "api", "ui", "role=sme & !advice_visible → ẩn decision, benefit, CIC | else trả full (SME ẩn RAROC)"),
        ],
    ),
    (
        "2. What-If & Call-Note — Mô phỏng kịch bản & Che PII trước khi trích xuất",
        "#FBF8EF",
        [
            ("alt", "ui", "api", "POST /what-if {adjustments}  |  OR  POST /call-note {raw_note, actor_id}"),
            ("note", "api", "api", "call-note only: pre-approval SME 403 → mask_pii_first()"),
            ("sync", "api", "agent", "call-note only: parse_call_note_assisted(masked_note) [regex → optional LLM JSON]"),
            ("return", "agent", "api", "ar_delay, sup_days, revenue_shock_pct, equity, invoice/bill_id"),
            ("sync", "api", "core", "simulate_what_if_cashflow() + evaluate_decision() [Decimal half-up]"),
            ("return", "core", "api", "adjusted_need, beyond_w26, adjusted_recommendation (422 nếu selector lỗi)"),
            ("sync", "api", "store", "Lưu scenarios[SCN-...] + append_audit(WHAT_IF_SIMULATED / CALL_NOTE_PARSED)"),
            ("return", "api", "ui", "WhatIfResponse / CallNoteParseResponse (scenario_id, fingerprint)"),
        ],
    ),
    (
        "3. Chat — AI Advisory Agent + Legal & Compliance Critic (B5 Fail-Closed)",
        "#F2F6FB",
        [
            ("sync", "ui", "api", "POST /api/v1/cases/{sme_id}/chat {role, persona, message, history}"),
            ("note", "api", "api", "mask_pii_first → scan_multi_turn_injection → scan_cross_sme_leakage → missing_data_gate"),
            ("sync", "api", "agent", "AgentOrchestrator.run_chat(masked_msg, masked_history, live_eval, gov)"),
            ("note", "agent", "agent", "select_and_run_tools() [8 tools; 4 credit tools bị chặn khi pre_approval_sme]"),
            ("sync", "agent", "rag", "query_legal_rag(query, as_of_date) via select_and_run_tools() [filter effective_from/to]"),
            ("return", "rag", "agent", "citations (corpus 2026.12.20-v2-audited)"),
            ("alt", "agent", "gw", "[pre_approval_sme OR !_should_call_llm()] deterministic only | [else] LLMGateway.generate(store=False; PDPL A05 prod)"),
            ("return", "gw", "agent", "content (Gemini → OpenAI → Deterministic fallback) + trace_id"),
            ("note", "agent", "agent", "_critic_verify(): approval, cross-SME, fraud/forgery, RAROC, verify_numbers(trusted_doc_ids)"),
            ("alt", "agent", "agent", "[fail] critic_remediated=True → fallback đã kiểm chứng → ultimate number-free safe reply"),
            ("return", "agent", "api", "AgentChatResult (reply, citations, used_tools, critic_remediated)"),
            ("sync", "api", "store", "append_audit(AI_CHAT_ANSWERED, prompt_version, prompt_sha256, trace_id)"),
            ("return", "api", "ui", "ChatResponse + GuardrailReport"),
        ],
    ),
    (
        "4. Maker–Checker & Report — Kiểm soát 4 mắt, Khóa SLA & Xuất báo cáo",
        "#FDF3F4",
        [
            ("sync", "ui", "api", "POST /api/v1/cases/{sme_id}/review/submit {maker_id, narrative, scenario_id}"),
            ("note", "api", "api", "C1+customer_data consent (409) · approval check (422) · R-19b gate (409) · verify_numbers (422)"),
            ("sync", "api", "store", "Đóng băng frozen_fingerprint_sha256, PENDING_REVIEW, audit REVIEW_SUBMITTED"),
            ("return", "api", "ui", "ReviewStateResponse (advice_visible=False)"),
            ("sync", "checker", "api", "POST /api/v1/cases/{sme_id}/review/decide {checker_id, action, review_date, comment}"),
            ("note", "api", "api", "Maker≠Checker (403) · backdate (409) · AC-08-01b comment (409) · FP/SLA AC-08-03/R-19b (409)"),
            ("sync", "api", "store", "APPROVE → advice_visible=True (REJECT/CHANGES → False) + audit REVIEW_{ACTION}"),
            ("return", "api", "checker", "ReviewStateResponse"),
            ("sync", "ui", "api", "GET /api/v1/cases/{sme_id}/report?role=sme"),
            ("sync", "api", "rag", "select_case_citations(summary, decision, as_of_date)"),
            ("return", "rag", "api", "citations theo đúng hồ sơ (HKD: CIR-29-2026 + DEC-254-2026)"),
            ("return", "api", "ui", "ReportResponse (mask_sme_decision: ẩn RAROC nếu role=sme)"),
        ],
    ),
]


def _find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("Không tìm thấy Google Chrome hoặc Microsoft Edge để render PNG.")


def build_svg() -> tuple[str, int, int]:
    width = 1960
    left_pad = 60
    right_pad = 60
    usable_w = width - left_pad - right_pad
    n = len(PARTICIPANTS)
    col_step = usable_w / (n - 1)
    xs = {pid: left_pad + i * col_step for i, (pid, *_) in enumerate(PARTICIPANTS)}

    header_y = 92
    box_w = 186
    box_h = 48
    cur_y = header_y + box_h + 26

    bg_elems: list[str] = []
    fg_elems: list[str] = []
    for title, bg, steps in SECTIONS:
        sec_start_y = cur_y
        sec_h = 34 + len(steps) * 40 + 14
        bg_elems.append(
            f'<rect x="26" y="{sec_start_y}" width="{width - 52}" height="{sec_h}" '
            f'rx="8" fill="{bg}" stroke="#CFDAD4" stroke-width="1.2"/>'
        )
        bg_elems.append(
            f'<rect x="26" y="{sec_start_y}" width="{width - 52}" height="28" '
            f'rx="8" fill="#063729"/>'
        )
        fg_elems.append(
            f'<text x="42" y="{sec_start_y + 19}" font-size="14" font-weight="700" fill="#F5D98E">'
            f"{html.escape(title)}</text>"
        )
        y = sec_start_y + 58
        for kind, src, dst, label in steps:
            x1 = xs[src]
            x2 = xs[dst]
            if kind == "note":
                nw = max(460, min(920, len(label) * 6.8 + 36))
                nx = max(42, min(width - 42 - nw, x1 - nw / 2))
                fg_elems.append(
                    f'<rect x="{nx:.1f}" y="{y - 16}" width="{nw:.1f}" height="27" rx="5" '
                    f'fill="#FFFDF5" stroke="#C99A2E" stroke-width="1.2" stroke-dasharray="4,2"/>'
                )
                fg_elems.append(
                    f'<text x="{nx + nw / 2:.1f}" y="{y + 2}" text-anchor="middle" '
                    f'font-size="11.5" font-weight="600" fill="#5B4208">{html.escape(label)}</text>'
                )
            elif kind == "alt":
                full_alt_text = f"ALT · {label}"
                needed_w = len(full_alt_text) * 6.6 + 28
                if src == dst:
                    aw = max(560, min(width - 84, needed_w))
                    ax = max(42, min(width - 42 - aw, x1 - aw / 2))
                else:
                    aw = max(abs(x2 - x1) + 48, needed_w)
                    aw = min(width - 84, aw)
                    ax = max(42, min(width - 42 - aw, (x1 + x2) / 2 - aw / 2))
                fg_elems.append(
                    f'<rect x="{ax:.1f}" y="{y - 16}" width="{aw:.1f}" height="27" rx="5" '
                    f'fill="#FFF5F5" stroke="#C8102E" stroke-width="1.3"/>'
                )
                fg_elems.append(
                    f'<text x="{ax + 12:.1f}" y="{y + 2}" font-size="11.2" font-weight="700" fill="#8F0B20">'
                    f"{html.escape(full_alt_text)}</text>"
                )
            else:
                is_ret = kind == "return"
                stroke = "#52665E" if is_ret else "#063729"
                dash = ' stroke-dasharray="6,4"' if is_ret else ""
                marker = "url(#arrRet)" if is_ret else "url(#arrSync)"
                fg_elems.append(
                    f'<line x1="{x1:.1f}" y1="{y}" x2="{x2:.1f}" y2="{y}" '
                    f'stroke="{stroke}" stroke-width="2"{dash} marker-end="{marker}"/>'
                )
                mid_x = (x1 + x2) / 2
                tw = min(1150, max(190, len(label) * 6.6 + 20))
                lx = max(38, min(width - 38 - tw, mid_x - tw / 2))
                fg_elems.append(
                    f'<rect x="{lx:.1f}" y="{y - 21}" width="{tw:.1f}" height="18" '
                    f'rx="3" fill="{bg}" opacity="0.96"/>'
                )
                fg_elems.append(
                    f'<text x="{lx + tw / 2:.1f}" y="{y - 8}" text-anchor="middle" '
                    f'font-size="11.5" font-weight="{"500" if is_ret else "600"}" '
                    f'fill="{"#3E524A" if is_ret else "#0E2E22"}">{html.escape(label)}</text>'
                )
            y += 40
        cur_y = sec_start_y + sec_h + 18

    footer_h = 56
    total_h = cur_y + box_h + footer_h
    lifeline_end_y = cur_y - 4

    lifelines: list[str] = []
    boxes_top: list[str] = []
    boxes_bot: list[str] = []
    for pid, line1, line2, fill, stroke in PARTICIPANTS:
        cx = xs[pid]
        lifelines.append(
            f'<line x1="{cx:.1f}" y1="{header_y + box_h}" x2="{cx:.1f}" y2="{lifeline_end_y}" '
            f'stroke="#9DB0A7" stroke-width="1.4" stroke-dasharray="5,5"/>'
        )
        for target, by in ((boxes_top, header_y), (boxes_bot, cur_y)):
            target.append(
                f'<rect x="{cx - box_w / 2:.1f}" y="{by}" width="{box_w}" height="{box_h}" '
                f'rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
            )
            target.append(
                f'<text x="{cx:.1f}" y="{by + 20}" text-anchor="middle" font-size="12.5" '
                f'font-weight="700" fill="#FFFFFF">{html.escape(line1)}</text>'
            )
            target.append(
                f'<text x="{cx:.1f}" y="{by + 37}" text-anchor="middle" font-size="10.2" '
                f'fill="#EAF3EE">{html.escape(line2)}</text>'
            )

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{total_h}" viewBox="0 0 {width} {total_h}" font-family="Segoe UI, Arial, sans-serif">
  <defs>
    <marker id="arrSync" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,1 L8.5,4.5 L0,8 Z" fill="#063729"/>
    </marker>
    <marker id="arrRet" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">
      <path d="M0,1 L8.5,4.5 L0,8" fill="none" stroke="#52665E" stroke-width="1.6"/>
    </marker>
  </defs>
  <rect x="0" y="0" width="{width}" height="{total_h}" fill="#FFFFFF"/>
  <rect x="26" y="18" width="{width - 52}" height="58" rx="9" fill="#063729"/>
  <rect x="26" y="72" width="{width - 52}" height="4" fill="#C99A2E"/>
  <text x="46" y="45" font-size="21" font-weight="700" fill="#FFFFFF">CashCompass — Sequence Diagram (4 Luồng Chính · Deliverable #6)</text>
  <text x="46" y="65" font-size="12.2" fill="#D8EAE2">Team VINfinity · Hack4Biz 2026 Round 2 · Khớp tên hàm &amp; endpoint thực tế trên FastAPI 0.3.0-agent-ml-live · Legal Corpus 2026.12.20-v2-audited</text>
  {"".join(bg_elems)}
  {"".join(lifelines)}
  {"".join(fg_elems)}
  {"".join(boxes_top)}
  {"".join(boxes_bot)}
  <text x="46" y="{total_h - 18}" font-size="11.2" fill="#52665E">Chú thích: Mũi tên liền = lời gọi đồng bộ · Mũi tên nét đứt = kết quả trả về · Khung vàng = kiểm tra/xử lý nội bộ · Khung đỏ = nhánh điều kiện / tường lửa</text>
  <text x="{width - 46}" y="{total_h - 18}" text-anchor="end" font-size="11.2" fill="#52665E">Theme Kit v1.0 · #063729 / #009B4D / #C8102E / #C99A2E</text>
</svg>
"""
    return svg, width, total_h


def build_mermaid() -> str:
    return """sequenceDiagram
    autonumber
    participant UI as RM/SME (UI)
    participant API as FastAPI (backend/main.py)
    participant CORE as Core Engine (src/core)
    participant ML as ML Cold-Start (src/ml)
    participant AGENT as Orchestrator + 8 Tools
    participant GW as LLMGateway (Gemini→OpenAI→Det.)
    participant RAG as Legal RAG
    participant STORE as Store + Audit SHA-256
    participant CHK as Credit Checker

    rect rgb(238, 246, 242)
    Note over UI,CHK: 1. Analyze
    UI->>API: GET /api/v1/cases/{sme_id}/analyze?role=&scenario_id=
    Note over API: _enforce_sme_actor_isolation (O-12 simulated header; 403 on mismatch/blank)
    API->>CORE: evaluate_case_core() (B(k), Appendix A, R-18 MILP, CFaR, R-19/R-19b)
    CORE-->>API: cf, wc, decision
    API->>ML: compute_ml_signals() (P0 read-only)
    ML-->>API: seasonal_overlay, health_score, anomaly_detector
    API->>STORE: build_governance() (SHA-256 fingerprint, SLA AC-08-03, consent)
    STORE-->>API: GovernanceState
    alt role=sme & !advice_visible
        API-->>UI: Pre-approval firewall (decision=None, hide benefit & CIC)
    else RM or approved SME
        API-->>UI: AnalyzeResponse (SME hides RAROC break-even)
    end
    end

    rect rgb(251, 248, 239)
    Note over UI,CHK: 2. What-If / Call-Note
    alt POST /what-if
        UI->>API: POST /api/v1/cases/{sme_id}/what-if
    else POST /call-note
        UI->>API: POST /api/v1/cases/{sme_id}/call-note
        Note over API: Pre-approval SME 403 → mask_pii_first()
        API->>AGENT: parse_call_note_assisted(masked_note)
        AGENT-->>API: extracted_adjustments
    end
    API->>CORE: simulate_what_if_cashflow() + evaluate_decision()
    CORE-->>API: adjusted_need, beyond_w26, adjusted_rec
    API->>STORE: Save scenario SCN-... + audit WHAT_IF_SIMULATED / CALL_NOTE_PARSED
    API-->>UI: WhatIfResponse / CallNoteParseResponse
    end

    rect rgb(242, 246, 251)
    Note over UI,CHK: 3. Chat (AI Advisory + Legal/Compliance Critic)
    UI->>API: POST /api/v1/cases/{sme_id}/chat
    Note over API: mask_pii_first → scan_multi_turn_injection → scan_cross_sme_leakage → missing_data_gate
    API->>AGENT: AgentOrchestrator.run_chat()
    Note over AGENT: select_and_run_tools() (8 read-only tools)
    AGENT->>RAG: query_legal_rag(as_of_date)
    RAG-->>AGENT: citations (2026.12.20-v2-audited)
    alt pre_approval_sme or !_should_call_llm()
        Note over AGENT: Deterministic allowlisted reply only (no external LLM)
    else RM or approved SME with LLM key & auto mode
        Note over AGENT,GW: Production requires customer consent & PDPL Art. 20/21 A05 filing
        AGENT->>GW: LLMGateway.generate(store=False)
        GW-->>AGENT: reply + trace_id
    end
    Note over AGENT: _critic_verify() (approval, cross-SME, fraud, RAROC, verify_numbers)
    AGENT-->>API: AgentChatResult (fail-closed fallback if violated)
    API->>STORE: append_audit(AI_CHAT_ANSWERED, prompt_version, prompt_sha256)
    API-->>UI: ChatResponse + GuardrailReport
    end

    rect rgb(253, 243, 244)
    Note over UI,CHK: 4. Maker-Checker & Report
    UI->>API: POST /api/v1/cases/{sme_id}/review/submit
    Note over API: C1 consent (409), approval check (422), R-19b gate (409), verify_numbers (422)
    API->>STORE: Freeze frozen_fingerprint_sha256, PENDING_REVIEW, REVIEW_SUBMITTED
    API-->>UI: ReviewStateResponse (advice_visible=False)
    CHK->>API: POST /api/v1/cases/{sme_id}/review/decide
    Note over API: Maker≠Checker (403), backdate/AC-08-01b/FP/SLA AC-08-03/R-19b (409)
    API->>STORE: APPROVE → advice_visible=True + audit REVIEW_APPROVE
    API-->>CHK: ReviewStateResponse
    UI->>API: GET /api/v1/cases/{sme_id}/report?role=sme
    API->>RAG: select_case_citations()
    RAG-->>API: case-specific citations
    API-->>UI: ReportResponse (mask_sme_decision applied)
    end
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_HTML.parent.mkdir(parents=True, exist_ok=True)

    svg, width, height = build_svg()
    OUT_SVG.write_text(svg, encoding="utf-8")
    OUT_MMD.write_text(build_mermaid(), encoding="utf-8")

    wrapper = (
        "<!doctype html><html><head><meta charset='UTF-8'/>"
        "<style>html,body{margin:0;padding:0;background:#fff;overflow:hidden;}</style>"
        f"</head><body>{svg}</body></html>"
    )
    TMP_HTML.write_text(wrapper, encoding="utf-8")

    browser = _find_browser()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--window-size={width},{height}",
        f"--screenshot={OUT_PNG.resolve()}",
        TMP_HTML.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not OUT_PNG.exists() or OUT_PNG.stat().st_size == 0:
        raise RuntimeError(
            f"Render PNG thất bại (code={res.returncode}): {res.stderr or res.stdout}"
        )

    print(f"SVG_SIZE: {width}x{height}")
    print(f"OK: {OUT_SVG} ({OUT_SVG.stat().st_size} bytes)")
    print(f"OK: {OUT_PNG} ({OUT_PNG.stat().st_size} bytes)")
    print(f"OK: {OUT_MMD} ({OUT_MMD.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
