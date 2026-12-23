"""Build Deliverable #6: High-Level Business Sequence Diagram (SVG, 2x Retina PNG, PDF, Mermaid .mmd).

Executive Banking Theme Kit v1.0 (GEMINI.md Stack A: Plus Jakarta Sans + JetBrains Mono).
Synced with CashCompass MVP (main @ 998674d), BRD v3.0, and Business Flow v3.3.

6 Business Actors × 4 High-Level Business Stages (zero API/code jargon):
01. Independent SME Self-Service & Data Consent (PDPL 91/2025)
02. RM Portfolio Triage, What-If Stress Test & AI Copilot (Independent Bank Track)
03. RM Verification, Evidence & Maker Submission
04. Independent 4-Eyes Checker Review, SLA Lock & Controlled Release
"""

from __future__ import annotations

import html
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "deliverables" / "06_Sequence_Diagram"
OUT_SVG = OUT_DIR / "VINfinity_Sequence Diagram.svg"
OUT_PNG = OUT_DIR / "VINfinity_Sequence Diagram.png"
OUT_PDF = OUT_DIR / "VINfinity_Sequence Diagram.pdf"
OUT_MMD = OUT_DIR / "VINfinity_Sequence Diagram.mmd"
TMP_HTML = ROOT / "logs" / "sequence_diagram.html"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

# 6 Business Actors: (id, line1, line2, header_fill, stroke, lane_tint)
# Exact GEMINI.md Section 2 Semantic Swimlane Palette
PARTICIPANTS: list[tuple[str, str, str, str, str, str]] = [
    ("sme", "SME / HKD Owner", "Self-Service Portal", "#1D5FA7", "#15477D", "#EFF6FF"),
    ("rm", "Relationship Manager", "Maker · Portfolio & Verify", "#C99A2E", "#96721F", "#FDF8EC"),
    ("checker", "Credit Checker", "Independent 4-Eyes", "#C8102E", "#8F0B20", "#FEF2F4"),
    ("engine", "CashCompass Engine", "0-LLM · Deterministic Math", "#063729", "#063729", "#E3F5EC"),
    ("ai", "AI Advisory Copilot", "PII-Safe · Legal Guardrails", "#5B3FD3", "#402B99", "#F3F0FF"),
    ("gov", "Governance & Audit", "Consent · SLA · SHA-256", "#0B4F3A", "#063729", "#F2FAF6"),
]

# Step tuple: (kind, src, dst, label)
# kind in {"sync", "return", "note", "alt"}
SECTIONS: list[tuple[str, str, str, list[tuple[str, str, str, str]]]] = [
    (
        "01",
        "Independent SME Self-Service & Data Consent (PDPL 91/2025)",
        "#EFF6FF",
        [
            ("sync", "sme", "engine", "Explore 26-week cashflow forecast & test What-If scenarios (delayed receipts, supplier +15d)"),
            ("return", "engine", "sme", "Show cashflow trough, safety buffer & funding need (credit advice stays locked behind firewall)"),
            ("sync", "sme", "gov", "Grant Data Sharing & CIC Consent (C1) via explicit confirmation modal"),
            ("return", "gov", "sme", "Unlock Best Engine Option immediately (bank-internal pricing e.g. 9.77% RAROC strictly hidden)"),
            ("sync", "sme", "ai", "Click 1-touch plain-language AI explanation (isolated from RM & Checker session)"),
            ("return", "ai", "sme", "Return verified plain-language explanation + legal citations (PII masked · numbers checked)"),
            (
                "alt",
                "sme",
                "gov",
                "Credit Case (SME0009 / SME1091): Request Financing OR Not Now  |  Structural Loss (SME0007 · R-19): Non-Credit Plan Only (0 Loan CTA)  |  Withdraw Consent → Instant Lock",
            ),
        ],
    ),
    (
        "02",
        "RM Portfolio Triage, What-If Stress Test & AI Copilot (Independent Bank Track)",
        "#FDF8EC",
        [
            ("sync", "rm", "engine", "Open 4-case portfolio (SME0009, SME1091, SME0007, SME1338) & inspect 26w forecast + product ranking"),
            ("return", "engine", "rm", "Return eligible/excluded products, VPBank benchmark (9.77% RM-only) & 10-criterion matrix (A1–A10)"),
            ("sync", "rm", "ai", 'Enter client call note (e.g., "All receipts delayed +2w, revenue −5%" or "Supplier +15d")'),
            ("sync", "ai", "engine", "Mask PII first → extract scenario parameters → run deterministic What-If recalculation"),
            ("return", "engine", "rm", "Auto-populate What-If form in 1 step (+ Undo) with adjusted shortfall & non-credit savings (1.5% early collection)"),
            ("sync", "rm", "ai", "Ask AI Assistant for case strengths, risks, required documents & Vietnam banking regulations"),
            ("return", "ai", "rm", "Return grounded bilingual (VI/EN) brief verified by Legal & Numeric Critic (fail-closed)"),
        ],
    ),
    (
        "03",
        "RM Verification, Evidence & Maker Submission",
        "#F2FAF6",
        [
            ("sync", "rm", "engine", "Verify checklist documents (3/3 or 4/4), record repayment evidence & optional product override with reason"),
            ("sync", "rm", "gov", "Attest accuracy & submit advisory package for independent 4-Eyes review"),
            ("note", "gov", "gov", "Pre-Submit Gates: Active C1 consent · No loan-approval promise · 100% numeric match · Freeze SHA-256 snapshot"),
            ("return", "gov", "rm", "Lock submission as Pending Review (SME1338 submits conditionally with A10 320.74M repayment gap flag)"),
        ],
    ),
    (
        "04",
        "Independent 4-Eyes Checker Review, SLA Lock & Controlled Release",
        "#FEF2F4",
        [
            ("sync", "checker", "gov", "Open side-by-side comparison (Engine pick vs RM selection, evidence & submission history)"),
            ("sync", "checker", "gov", "Run Disbursement SLA Check (Review Date + Disbursement Lead Days ≤ Payment Due Date)"),
            (
                "alt",
                "checker",
                "gov",
                "SLA Violated (e.g. SME1091 on 18/12) OR Unverified Repayment Gap (SME1338 A10: 320.74M) → APPROVE Hard-Locked (Request Changes / Reject Only)",
            ),
            ("sync", "checker", "gov", "Issue independent decision (Maker ≠ Checker): Approve, Request Changes, or Reject (comment required)"),
            ("return", "gov", "checker", "Append immutable SHA-256 audit log & display decision outcome (Approve releases; Changes/Reject re-mask)"),
            ("return", "gov", "sme", "Deliver formal advisory report (Advisory Only · Not a Credit Decision · Live CIC Gate C2 deferred to Stage 6)"),
        ],
    ),
]


def _find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("Google Chrome or Microsoft Edge not found for rendering PNG/PDF.")


def _estimate_text_width(text: str, font_size: float, bold: bool = False) -> float:
    return len(text) * font_size * (0.56 if bold else 0.525)


def build_svg() -> tuple[str, int, int]:
    width = 1860
    left_pad = 152
    right_pad = 152
    usable_w = width - left_pad - right_pad
    n = len(PARTICIPANTS)
    col_step = usable_w / (n - 1)
    xs = {pid: left_pad + i * col_step for i, (pid, *_) in enumerate(PARTICIPANTS)}

    brand_bar_y = 0
    header_box_y = 22
    header_box_h = 72
    part_y = 112
    box_w = 228
    box_h = 56
    cur_y = part_y + box_h + 26

    lane_rects: list[str] = []
    bg_elems: list[str] = []
    fg_elems: list[str] = []

    for idx, title, bg, steps in SECTIONS:
        sec_start_y = cur_y
        row_h = 46
        sec_h = 38 + len(steps) * row_h + 16
        bg_elems.append(
            f'<rect x="30" y="{sec_start_y}" width="{width - 60}" height="{sec_h}" '
            f'rx="9" fill="{bg}" stroke="#DCE5E0" stroke-width="1.3"/>'
        )
        bg_elems.append(
            f'<rect x="30" y="{sec_start_y}" width="{width - 60}" height="32" '
            f'rx="9" fill="#063729"/>'
        )
        bg_elems.append(
            f'<rect x="30" y="{sec_start_y + 20}" width="{width - 60}" height="12" fill="#063729"/>'
        )
        bg_elems.append(
            f'<rect x="30" y="{sec_start_y + 30}" width="{width - 60}" height="2.2" fill="#009B4D"/>'
        )
        fg_elems.append(
            f'<text x="48" y="{sec_start_y + 21}" font-family="JetBrains Mono, Consolas, monospace" '
            f'font-size="13.5" font-weight="700" fill="#10B981">{html.escape(idx)}</text>'
        )
        fg_elems.append(
            f'<text x="78" y="{sec_start_y + 21}" font-family="Plus Jakarta Sans, Segoe UI, sans-serif" '
            f'font-size="14.5" font-weight="700" fill="#FFFFFF">{html.escape(title)}</text>'
        )

        y = sec_start_y + 68
        for kind, src, dst, label in steps:
            x1 = xs[src]
            x2 = xs[dst]
            if kind == "note":
                tw = _estimate_text_width(label, 11.6, bold=True) + 38
                nw = max(560.0, min(width - 120.0, tw))
                nx = max(48.0, min(width - 48.0 - nw, x1 - nw / 2))
                fg_elems.append(
                    f'<rect x="{nx:.1f}" y="{y - 17}" width="{nw:.1f}" height="29" rx="6" '
                    f'fill="#FDF8EC" stroke="#C99A2E" stroke-width="1.35" stroke-dasharray="4,2"/>'
                )
                fg_elems.append(
                    f'<text x="{nx + nw / 2:.1f}" y="{y + 2}" text-anchor="middle" '
                    f'font-family="Plus Jakarta Sans, Segoe UI, sans-serif" '
                    f'font-size="11.6" font-weight="600" fill="#5C4308">{html.escape(label)}</text>'
                )
            elif kind == "alt":
                full_alt = f"DECISION  ·  {label}"
                needed = _estimate_text_width(full_alt, 11.2, bold=True) + 40
                aw = max(abs(x2 - x1) + 90, needed)
                aw = min(width - 92.0, aw)
                ax = max(46.0, min(width - 46.0 - aw, (x1 + x2) / 2 - aw / 2))
                fg_elems.append(
                    f'<rect x="{ax:.1f}" y="{y - 17}" width="{aw:.1f}" height="29" rx="6" '
                    f'fill="#FEF2F4" stroke="#C8102E" stroke-width="1.4"/>'
                )
                fg_elems.append(
                    f'<text x="{ax + aw / 2:.1f}" y="{y + 2}" text-anchor="middle" '
                    f'font-family="Plus Jakarta Sans, Segoe UI, sans-serif" '
                    f'font-size="11.2" font-weight="700" fill="#8F0B20">{html.escape(full_alt)}</text>'
                )
            else:
                is_ret = kind == "return"
                stroke = "#475569" if is_ret else "#063729"
                dash = ' stroke-dasharray="6,4"' if is_ret else ""
                marker = "url(#arrRet)" if is_ret else "url(#arrSync)"
                fg_elems.append(
                    f'<line x1="{x1:.1f}" y1="{y}" x2="{x2:.1f}" y2="{y}" '
                    f'stroke="{stroke}" stroke-width="2.1"{dash} marker-end="{marker}"/>'
                )
                mid_x = (x1 + x2) / 2
                tw = min(width - 120.0, max(260.0, _estimate_text_width(label, 11.8, bold=not is_ret) + 34))
                lx = max(46.0, min(width - 46.0 - tw, mid_x - tw / 2))
                fg_elems.append(
                    f'<rect x="{lx:.1f}" y="{y - 23}" width="{tw:.1f}" height="20" '
                    f'rx="4" fill="#FFFFFF" stroke="#DCE5E0" stroke-width="0.8" opacity="0.96"/>'
                )
                fg_elems.append(
                    f'<text x="{lx + tw / 2:.1f}" y="{y - 9}" text-anchor="middle" '
                    f'font-family="Plus Jakarta Sans, Segoe UI, sans-serif" font-size="11.6" '
                    f'font-weight="{"500" if is_ret else "600"}" '
                    f'fill="{"#334155" if is_ret else "#063729"}">{html.escape(label)}</text>'
                )
            y += row_h
        cur_y = sec_start_y + sec_h + 18

    bot_part_y = cur_y
    legend_y = bot_part_y + box_h + 28
    footer_bar_y = legend_y + 20
    total_h = footer_bar_y + 46
    lifeline_end_y = bot_part_y - 2

    lifelines: list[str] = []
    boxes_top: list[str] = []
    boxes_bot: list[str] = []
    for pid, line1, line2, fill, stroke, tint in PARTICIPANTS:
        cx = xs[pid]
        lane_rects.append(
            f'<rect x="{cx - box_w / 2:.1f}" y="{part_y + box_h}" width="{box_w}" '
            f'height="{lifeline_end_y - (part_y + box_h)}" fill="{tint}" opacity="0.18"/>'
        )
        lifelines.append(
            f'<line x1="{cx:.1f}" y1="{part_y + box_h}" x2="{cx:.1f}" y2="{lifeline_end_y}" '
            f'stroke="{stroke}" stroke-opacity="0.42" stroke-width="1.4" stroke-dasharray="5,5"/>'
        )
        for target, by in ((boxes_top, part_y), (boxes_bot, bot_part_y)):
            target.append(
                f'<rect x="{cx - box_w / 2:.1f}" y="{by}" width="{box_w}" height="{box_h}" '
                f'rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
            )
            target.append(
                f'<text x="{cx:.1f}" y="{by + 24}" text-anchor="middle" '
                f'font-family="Plus Jakarta Sans, Segoe UI, sans-serif" '
                f'font-size="13.5" font-weight="700" fill="#FFFFFF">{html.escape(line1)}</text>'
            )
            target.append(
                f'<text x="{cx:.1f}" y="{by + 42}" text-anchor="middle" '
                f'font-family="JetBrains Mono, Consolas, monospace" '
                f'font-size="10.2" fill="#E3F5EC">{html.escape(line2)}</text>'
            )

    compass = (
        '<g transform="translate(48, 36)">'
        '<rect width="44" height="44" rx="10" fill="#009B4D"/>'
        '<circle cx="22" cy="22" r="14.5" fill="none" stroke="#FFFFFF" stroke-width="1.6" opacity="0.68"/>'
        '<polygon points="22,6.5 26.8,22 22,22 17.2,22" fill="#C8102E"/>'
        '<polygon points="22,37.5 26.8,22 22,22 17.2,22" fill="#FFFFFF"/>'
        '<circle cx="22" cy="22" r="2.2" fill="#063729"/>'
        "</g>"
    )

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{total_h}" viewBox="0 0 {width} {total_h}" font-family="Plus Jakarta Sans, Segoe UI, Arial, sans-serif">
  <defs>
    <linearGradient id="hdrGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#063729"/>
      <stop offset="100%" stop-color="#0B4F3A"/>
    </linearGradient>
    <marker id="arrSync" markerWidth="10" markerHeight="10" refX="8.5" refY="5" orient="auto">
      <path d="M0,1 L9,5 L0,9 Z" fill="#063729"/>
    </marker>
    <marker id="arrRet" markerWidth="10" markerHeight="10" refX="8.5" refY="5" orient="auto">
      <path d="M0,1 L9,5 L0,9" fill="none" stroke="#475569" stroke-width="1.7"/>
    </marker>
  </defs>
  <rect x="0" y="0" width="{width}" height="{total_h}" fill="#FFFFFF"/>
  <!-- Signature dual-tone top brand bar: 96% Emerald + 4% Crimson spark -->
  <rect x="0" y="{brand_bar_y}" width="{int(width * 0.96)}" height="6" fill="#009B4D"/>
  <rect x="{int(width * 0.96)}" y="{brand_bar_y}" width="{width - int(width * 0.96)}" height="6" fill="#C8102E"/>
  <!-- Header Card -->
  <rect x="30" y="{header_box_y}" width="{width - 60}" height="{header_box_h}" rx="10" fill="url(#hdrGrad)"/>
  {compass}
  <text x="106" y="52" font-size="24" font-weight="800" fill="#FFFFFF">Cash<tspan fill="#10B981">Compass</tspan> — Business Sequence Diagram (Deliverable #6)</text>
  <text x="106" y="75" font-size="12.5" fill="#DCECE4">TEAM VINFINITY · HACK4BIZ S1 × VPBANK · High-Level Executive Banking Flow · BRD v3.0 / BF v3.3 · 4 Canonical Cases (SME0009 · SME1091 · SME0007 · SME1338)</text>
  <rect x="{width - 350}" y="39" width="302" height="38" rx="19" fill="#063729" stroke="#009B4D" stroke-width="1.3"/>
  <text x="{width - 199}" y="62" text-anchor="middle" font-family="JetBrains Mono, Consolas, monospace" font-size="11.2" font-weight="700" fill="#E3F5EC">2 Decoupled Tracks · AI-Assisted</text>
  {"".join(bg_elems)}
  {"".join(lane_rects)}
  {"".join(lifelines)}
  {"".join(fg_elems)}
  {"".join(boxes_top)}
  {"".join(boxes_bot)}
  <!-- Legend -->
  <text x="34" y="{legend_y}" font-size="11.4" fill="#475569">
    <tspan font-weight="700" fill="#063729">Legend:</tspan> Solid arrow = Action / Request · Dashed arrow = Outcome / Response · Gold dashed box = Mandatory Control Gate · Crimson box = Decision Rule / Safeguard · Phase 2 Roadmap: STANDARD RM self-release + QA sampling, BF-11c two-way advisory
  </text>
  <!-- Mandatory Case §6.4 & Art. 102(4) Law 32/2024 Footer -->
  <line x1="30" y1="{footer_bar_y}" x2="{width - 30}" y2="{footer_bar_y}" stroke="#DCE5E0" stroke-width="1.1"/>
  <text x="34" y="{footer_bar_y + 26}" font-size="11.6" font-weight="600" fill="#64748B">Advisory Only · Synthetic Data · Not a Credit Decision</text>
  <text x="{width - 34}" y="{footer_bar_y + 26}" text-anchor="end" font-size="11.6" font-weight="700" fill="#0B4F3A">Team VINfinity · Hack4Biz S1 × VPBank · Deliverable #6 · Page 1 / 1</text>
</svg>
"""
    return svg, width, total_h


def build_mermaid() -> str:
    return """sequenceDiagram
    autonumber
    participant SME as SME / HKD Owner (Self-Service Portal)
    participant RM as Relationship Manager (Maker)
    participant CHK as Credit Checker (Independent 4-Eyes)
    participant ENG as CashCompass Engine (0-LLM Math)
    participant AI as AI Advisory Copilot (PII-Safe)
    participant GOV as Governance & Audit (Consent · SLA · SHA-256)

    rect rgb(239, 246, 255)
    Note over SME,GOV: 01. Independent SME Self-Service & Data Consent (PDPL 91/2025)
    SME->>ENG: Explore 26-week cashflow forecast & test What-If scenarios
    ENG-->>SME: Show trough, safety buffer & funding need (advice locked behind firewall)
    SME->>GOV: Grant Data Sharing & CIC Consent (C1) via confirmation modal
    GOV-->>SME: Unlock Best Engine Option (9.77% RAROC strictly hidden)
    SME->>AI: Click 1-touch plain-language AI explanation (isolated from RM)
    AI-->>SME: Return verified explanation + legal citations (PII masked)
    alt Credit Case (SME0009 / SME1091)
        SME->>GOV: Choose Request Financing OR Not Now
    else Structural Loss (SME0007 · R-19)
        SME->>GOV: Non-Credit Recovery Plan only (0 loan button)
    else Withdraw Consent
        SME->>GOV: Instant re-lock & wipe SME session (RM untouched)
    end
    end

    rect rgb(253, 248, 236)
    Note over SME,GOV: 02. RM Portfolio Triage, What-If Stress Test & AI Copilot
    RM->>ENG: Open 4-case portfolio & inspect 26w forecast + product ranking
    ENG-->>RM: Return options, VPBank benchmark (9.77% RM-only) & 10-criterion matrix (A1–A10)
    RM->>AI: Enter client call note ("All receipts +2w, revenue -5%" / "Supplier +15d")
    AI->>ENG: Mask PII → extract parameters → run deterministic What-If
    ENG-->>RM: Auto-populate form in 1 step (+ Undo) + 1.5% early-collection savings
    RM->>AI: Ask AI Assistant for strengths, risks, docs & Vietnam regulations
    AI-->>RM: Return grounded bilingual (VI/EN) brief (fail-closed critic)
    end

    rect rgb(242, 250, 246)
    Note over SME,GOV: 03. RM Verification, Evidence & Maker Submission
    RM->>ENG: Verify documents (3/3 or 4/4), record evidence & optional override reason
    RM->>GOV: Attest accuracy & submit advisory package for 4-Eyes review
    Note over GOV: Active C1 consent · No loan-approval promise · 100% numeric match · Freeze SHA-256
    GOV-->>RM: Pending Review (SME1338 submits conditionally with A10 320.74M gap flag)
    end

    rect rgb(254, 242, 244)
    Note over SME,GOV: 04. Independent 4-Eyes Checker Review, SLA Lock & Controlled Release
    CHK->>GOV: Open side-by-side comparison (Engine vs RM, evidence & history)
    CHK->>GOV: Run Disbursement SLA Check (Review Date + Lead Days <= Due Date)
    alt SLA Violated (SME1091 on 18/12) OR Unverified Gap (SME1338 A10: 320.74M)
        Note over CHK,GOV: APPROVE Hard-Locked (Request Changes / Reject Only)
    end
    CHK->>GOV: Independent decision (Maker != Checker): Approve / Request Changes / Reject
    GOV-->>CHK: Append immutable SHA-256 audit & show decision outcome
    GOV-->>SME: Deliver formal advisory report (Live CIC Gate C2 deferred to Stage 6)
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
        "<link rel='stylesheet' href='https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap'/>"
        f"<style>@page{{size:{width}px {height}px;margin:0;}}html,body{{margin:0;padding:0;background:#fff;overflow:hidden;width:{width}px;height:{height}px;}}svg{{display:block;width:{width}px;height:{height}px;}}</style>"
        f"</head><body>{svg}</body></html>"
    )
    TMP_HTML.write_text(wrapper, encoding="utf-8")

    browser = _find_browser()
    png_cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        f"--window-size={width},{height}",
        f"--screenshot={OUT_PNG.resolve()}",
        TMP_HTML.resolve().as_uri(),
    ]
    res_png = subprocess.run(png_cmd, capture_output=True, text=True, check=False)
    if res_png.returncode != 0 or not OUT_PNG.exists() or OUT_PNG.stat().st_size == 0:
        raise RuntimeError(f"Render PNG failed (code={res_png.returncode}): {res_png.stderr or res_png.stdout}")

    pdf_cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF.resolve()}",
        TMP_HTML.resolve().as_uri(),
    ]
    res_pdf = subprocess.run(pdf_cmd, capture_output=True, text=True, check=False)
    if res_pdf.returncode != 0 or not OUT_PDF.exists() or OUT_PDF.stat().st_size == 0:
        raise RuntimeError(f"Render PDF failed (code={res_pdf.returncode}): {res_pdf.stderr or res_pdf.stdout}")

    print(f"SVG_SIZE: {width}x{height} (PNG rendered at 2x Retina)")
    for p in (OUT_SVG, OUT_PNG, OUT_PDF, OUT_MMD):
        print(f"OK: {p} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
