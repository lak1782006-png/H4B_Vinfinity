"""Build Deliverable #6: High-Level Business Sequence Diagram (SVG, 2x Retina PNG, PDF, Mermaid .mmd).

Unified CashCompass Executive Banking Theme Kit (VPBank Forest/Emerald/Crimson + Plus Jakarta Sans + JetBrains Mono).
Aligned with VINfinity_Theme Kit/diagram-style-guide.md, theme-tokens.json, and Business Flow v3.3.

6 Business Actors × 4 High-Level Business Stages (content preserved verbatim):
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

# 6 Business Actors: (id, line1, line2, accent_bar, card_fill, card_stroke, title_ink, sub_ink)
# Locked to VINfinity_Theme Kit/diagram-style-guide.md & theme-tokens.json semantic palette
PARTICIPANTS: list[tuple[str, str, str, str, str, str, str, str]] = [
    ("sme", "SME / HKD Owner", "Self-Service Portal", "#1D5FA7", "#EFF6FF", "#93C5FD", "#134E8E", "#1D5FA7"),
    ("rm", "Relationship Manager", "Maker · Portfolio & Verify", "#C99A2E", "#FDF8EC", "#E5C77B", "#7A5810", "#96721F"),
    ("checker", "Credit Checker", "Independent 4-Eyes", "#C8102E", "#FEF2F4", "#F5A3B1", "#8F0B20", "#B91C1C"),
    ("engine", "CashCompass Engine", "0-LLM · Deterministic Math", "#063729", "#E3F5EC", "#6EC498", "#063729", "#0B4F3A"),
    ("ai", "AI Advisory Copilot", "PII-Safe · Legal Guardrails", "#5B3FD3", "#F3F0FF", "#B8A6F5", "#3B2699", "#5B3FD3"),
    ("gov", "Governance & Audit", "Consent · SLA · SHA-256", "#0B4F3A", "#F2FAF6", "#86C9A8", "#063729", "#0B4F3A"),
]

# Step tuple: (kind, src, dst, label)
# kind in {"sync", "return", "note", "alt"}
# Stage tuple: (idx, title, stage_accent, stage_tint, steps)
SECTIONS: list[tuple[str, str, str, str, list[tuple[str, str, str, str]]]] = [
    (
        "01",
        "Independent SME Self-Service & Data Consent (PDPL 91/2025)",
        "#1D5FA7",
        "#F7FAFF",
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
        "#C99A2E",
        "#FFFDF7",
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
        "#008A43",
        "#F6FBF8",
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
        "#C8102E",
        "#FFF9FA",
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
    return len(text) * font_size * (0.565 if bold else 0.53)


def build_svg() -> tuple[str, int, int]:
    width = 1920
    margin_x = 34
    left_pad = 164
    right_pad = 164
    usable_w = width - left_pad - right_pad
    n = len(PARTICIPANTS)
    col_step = usable_w / (n - 1)
    xs = {pid: left_pad + i * col_step for i, (pid, *_) in enumerate(PARTICIPANTS)}

    header_h = 98
    part_y = header_h + 24
    box_w = 246
    box_h = 62
    cur_y = part_y + box_h + 24

    lane_rects: list[str] = []
    bg_elems: list[str] = []
    fg_elems: list[str] = []

    for idx, title, stage_accent, stage_tint, steps in SECTIONS:
        sec_start_y = cur_y
        sec_hdr_h = 38
        row_h = 54
        sec_h = sec_hdr_h + len(steps) * row_h + 18

        # Stage outer card
        bg_elems.append(
            f'<rect x="{margin_x}" y="{sec_start_y}" width="{width - 2 * margin_x}" height="{sec_h}" '
            f'rx="10" fill="{stage_tint}" stroke="#DCE5E0" stroke-width="1.35"/>'
        )
        # Stage top header strip (clean mint-slate Executive Banking style matching Business Flow)
        bg_elems.append(
            f'<path d="M{margin_x + 10},{sec_start_y} H{width - margin_x - 10} '
            f'Q{width - margin_x},{sec_start_y} {width - margin_x},{sec_start_y + 10} '
            f'V{sec_start_y + sec_hdr_h} H{margin_x} V{sec_start_y + 10} '
            f'Q{margin_x},{sec_start_y} {margin_x + 10},{sec_start_y} Z" '
            f'fill="#EDF6F1"/>'
        )
        # Hairline divider under stage header
        bg_elems.append(
            f'<line x1="{margin_x}" y1="{sec_start_y + sec_hdr_h}" '
            f'x2="{width - margin_x}" y2="{sec_start_y + sec_hdr_h}" '
            f'stroke="#CFE3D8" stroke-width="1.2"/>'
        )
        # Left semantic accent bar along the stage header
        bg_elems.append(
            f'<rect x="{margin_x}" y="{sec_start_y}" width="6" height="{sec_hdr_h}" '
            f'rx="3" fill="{stage_accent}"/>'
        )
        # Stage number pill
        fg_elems.append(
            f'<rect x="{margin_x + 18}" y="{sec_start_y + 7}" width="36" height="24" rx="6" fill="#063729"/>'
        )
        fg_elems.append(
            f'<text x="{margin_x + 36}" y="{sec_start_y + 23.5}" text-anchor="middle" '
            f'font-family="JetBrains Mono, Consolas, monospace" '
            f'font-size="12.5" font-weight="700" fill="#00D46A">{html.escape(idx)}</text>'
        )
        # Stage title
        fg_elems.append(
            f'<text x="{margin_x + 66}" y="{sec_start_y + 24}" '
            f'font-family="Plus Jakarta Sans, Segoe UI, sans-serif" '
            f'font-size="15" font-weight="700" fill="#063729">{html.escape(title)}</text>'
        )

        y = sec_start_y + sec_hdr_h + 36
        for kind, src, dst, label in steps:
            x1 = xs[src]
            x2 = xs[dst]
            if kind == "note":
                tw = _estimate_text_width(label, 12.6, bold=True) + 52
                nw = max(620.0, min(width - 2 * margin_x - 36.0, tw))
                nx = max(margin_x + 18.0, min(width - margin_x - 18.0 - nw, x1 - nw / 2))
                fg_elems.append(
                    f'<rect x="{nx:.1f}" y="{y - 18}" width="{nw:.1f}" height="34" rx="7" '
                    f'fill="#FDF8EC" stroke="#C99A2E" stroke-width="1.5" stroke-dasharray="5,3" filter="url(#softShadow)"/>'
                )
                fg_elems.append(
                    f'<rect x="{nx:.1f}" y="{y - 18}" width="5" height="34" rx="2.5" fill="#C99A2E"/>'
                )
                fg_elems.append(
                    f'<text x="{nx + nw / 2 + 2:.1f}" y="{y + 3.5}" text-anchor="middle" '
                    f'font-family="Plus Jakarta Sans, Segoe UI, sans-serif" '
                    f'font-size="12.6" font-weight="600" fill="#5C4308">{html.escape(label)}</text>'
                )
            elif kind == "alt":
                badge_w = 88.0
                text_w = _estimate_text_width(label, 12.2, bold=True)
                aw = max(abs(x2 - x1) + 120.0, badge_w + text_w + 46.0)
                aw = min(width - 2 * margin_x - 32.0, aw)
                ax = max(margin_x + 16.0, min(width - margin_x - 16.0 - aw, (x1 + x2) / 2 - aw / 2))
                fg_elems.append(
                    f'<rect x="{ax:.1f}" y="{y - 18}" width="{aw:.1f}" height="34" rx="7" '
                    f'fill="#FEF2F4" stroke="#C8102E" stroke-width="1.5" filter="url(#softShadow)"/>'
                )
                fg_elems.append(
                    f'<rect x="{ax + 7:.1f}" y="{y - 12}" width="{badge_w:.1f}" height="22" rx="5" fill="#C8102E"/>'
                )
                fg_elems.append(
                    f'<text x="{ax + 7 + badge_w / 2:.1f}" y="{y + 3}" text-anchor="middle" '
                    f'font-family="JetBrains Mono, Consolas, monospace" '
                    f'font-size="10.8" font-weight="700" fill="#FFFFFF">DECISION</text>'
                )
                fg_elems.append(
                    f'<text x="{ax + badge_w + 18 + (aw - badge_w - 26) / 2:.1f}" y="{y + 3.5}" text-anchor="middle" '
                    f'font-family="Plus Jakarta Sans, Segoe UI, sans-serif" '
                    f'font-size="12.2" font-weight="700" fill="#8F0B20">{html.escape(label)}</text>'
                )
            else:
                is_ret = kind == "return"
                stroke = "#475569" if is_ret else "#063729"
                dash = ' stroke-dasharray="7,4"' if is_ret else ""
                marker = "url(#arrRet)" if is_ret else "url(#arrSync)"
                # Endpoint anchor dot on sender lifeline
                fg_elems.append(
                    f'<circle cx="{x1:.1f}" cy="{y + 6}" r="3.4" fill="{stroke}"/>'
                )
                # Arrow line
                fg_elems.append(
                    f'<line x1="{x1:.1f}" y1="{y + 6}" x2="{x2:.1f}" y2="{y + 6}" '
                    f'stroke="{stroke}" stroke-width="2.1"{dash} marker-end="{marker}"/>'
                )
                # Crisp white pill label centered above the arrow
                mid_x = (x1 + x2) / 2
                tw = min(width - 2 * margin_x - 40.0, max(280.0, _estimate_text_width(label, 12.6, bold=not is_ret) + 34))
                lx = max(margin_x + 20.0, min(width - margin_x - 20.0 - tw, mid_x - tw / 2))
                fg_elems.append(
                    f'<rect x="{lx:.1f}" y="{y - 21}" width="{tw:.1f}" height="23" '
                    f'rx="5" fill="#FFFFFF" stroke="#DCE5E0" stroke-width="0.95" opacity="0.98"/>'
                )
                fg_elems.append(
                    f'<text x="{lx + tw / 2:.1f}" y="{y - 5.5}" text-anchor="middle" '
                    f'font-family="Plus Jakarta Sans, Segoe UI, sans-serif" font-size="12.6" '
                    f'font-weight="{"500" if is_ret else "600"}" '
                    f'fill="{"#334155" if is_ret else "#063729"}">{html.escape(label)}</text>'
                )
            y += row_h
        cur_y = sec_start_y + sec_h + 16

    bot_part_y = cur_y + 4
    legend_y = bot_part_y + box_h + 22
    legend_h = 38
    footer_bar_y = legend_y + legend_h + 16
    total_h = footer_bar_y + 44
    lifeline_end_y = bot_part_y - 2

    lifelines: list[str] = []
    boxes_top: list[str] = []
    boxes_bot: list[str] = []
    for pid, line1, line2, accent, card_fill, card_stroke, title_ink, sub_ink in PARTICIPANTS:
        cx = xs[pid]
        lane_rects.append(
            f'<rect x="{cx - box_w / 2:.1f}" y="{part_y + box_h}" width="{box_w}" '
            f'height="{lifeline_end_y - (part_y + box_h)}" fill="{card_fill}" opacity="0.16"/>'
        )
        lifelines.append(
            f'<line x1="{cx:.1f}" y1="{part_y + box_h}" x2="{cx:.1f}" y2="{lifeline_end_y}" '
            f'stroke="{accent}" stroke-opacity="0.38" stroke-width="1.45" stroke-dasharray="5,5"/>'
        )
        for target, by in ((boxes_top, part_y), (boxes_bot, bot_part_y)):
            bx = cx - box_w / 2
            # Soft elevated semantic actor card
            target.append(
                f'<rect x="{bx:.1f}" y="{by}" width="{box_w}" height="{box_h}" '
                f'rx="8" fill="{card_fill}" stroke="{card_stroke}" stroke-width="1.4" filter="url(#softShadow)"/>'
            )
            # Crisp 4.5px top semantic accent bar
            target.append(
                f'<path d="M{bx + 8:.1f},{by} H{bx + box_w - 8:.1f} '
                f'Q{bx + box_w:.1f},{by} {bx + box_w:.1f},{by + 6} '
                f'H{bx:.1f} Q{bx:.1f},{by} {bx + 8:.1f},{by} Z" fill="{accent}"/>'
            )
            target.append(
                f'<text x="{cx:.1f}" y="{by + 28}" text-anchor="middle" '
                f'font-family="Plus Jakarta Sans, Segoe UI, sans-serif" '
                f'font-size="14.2" font-weight="700" fill="{title_ink}">{html.escape(line1)}</text>'
            )
            target.append(
                f'<text x="{cx:.1f}" y="{by + 47}" text-anchor="middle" '
                f'font-family="JetBrains Mono, Consolas, monospace" '
                f'font-size="10.6" font-weight="600" fill="{sub_ink}">{html.escape(line2)}</text>'
            )

    # Authentic CashCompass Vector Mark (matches _doc_theme.py & A4 Dark Executive Covers)
    compass = (
        '<g transform="translate(38, 25)">'
        '<rect width="50" height="50" rx="12" fill="rgba(255,255,255,0.06)" stroke="rgba(0,210,106,0.45)" stroke-width="1.4"/>'
        '<g transform="translate(8, 8) scale(1.214)">'
        '<circle cx="14" cy="14" r="12.2" stroke="#00D26A" stroke-width="1.8" fill="none"/>'
        '<path d="M14 4.5 L16.2 11.8 L23.5 14 L16.2 16.2 L14 23.5 L11.8 16.2 L4.5 14 L11.8 11.8 Z" '
        'stroke="#FFFFFF" stroke-width="1.4" fill="rgba(0,210,106,0.22)"/>'
        '<circle cx="14" cy="14" r="2.3" fill="#E31837"/>'
        "</g></g>"
    )

    # Subtle decorative compass watermark inside top-right header banner
    hdr_watermark = (
        f'<g transform="translate({width - 210}, -46)" opacity="0.09">'
        '<circle cx="95" cy="95" r="88" stroke="#00D26A" stroke-width="2" fill="none"/>'
        '<circle cx="95" cy="95" r="70" stroke="#00D26A" stroke-width="1.2" stroke-dasharray="4 6" fill="none"/>'
        '<path d="M95 14 L106 84 L176 95 L106 106 L95 176 L84 106 L14 95 L84 84 Z" stroke="#00D26A" stroke-width="1.6" fill="none"/>'
        "</g>"
    )

    # Visual Legend Strip (preserving exact wording with clean graphic swatches)
    legend_strip = (
        f'<rect x="{margin_x}" y="{legend_y}" width="{width - 2 * margin_x}" height="{legend_h}" '
        f'rx="8" fill="#F5F8F6" stroke="#DCE5E0" stroke-width="1.1"/>'
        f'<text x="{margin_x + 16}" y="{legend_y + 23.5}" font-size="12" fill="#475569">'
        f'<tspan font-weight="700" fill="#063729">Legend:</tspan>'
        f'  Solid arrow = Action / Request  ·  Dashed arrow = Outcome / Response  ·  '
        f'Gold dashed box = Mandatory Control Gate  ·  Crimson box = Decision Rule / Safeguard  ·  '
        f'Phase 2 Roadmap: STANDARD RM self-release + QA sampling, BF-11c two-way advisory'
        f'</text>'
    )

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{total_h}" viewBox="0 0 {width} {total_h}" font-family="Plus Jakarta Sans, Segoe UI, Arial, sans-serif">
  <defs>
    <linearGradient id="hdrGrad" x1="0" y1="0" x2="1" y2="0.4">
      <stop offset="0%" stop-color="#04241B"/>
      <stop offset="58%" stop-color="#063729"/>
      <stop offset="100%" stop-color="#0B4F3A"/>
    </linearGradient>
    <linearGradient id="topBrandBar" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#00B85C"/>
      <stop offset="84%" stop-color="#009B4D"/>
      <stop offset="84%" stop-color="#E31837"/>
      <stop offset="100%" stop-color="#E31837"/>
    </linearGradient>
    <filter id="softShadow" x="-4%" y="-10%" width="108%" height="130%">
      <feDropShadow dx="0" dy="2" stdDeviation="2.5" flood-color="#063729" flood-opacity="0.07"/>
    </filter>
    <marker id="arrSync" markerWidth="10" markerHeight="10" refX="8.5" refY="5" orient="auto">
      <path d="M0,1.2 L9,5 L0,8.8 Z" fill="#063729"/>
    </marker>
    <marker id="arrRet" markerWidth="10" markerHeight="10" refX="8.5" refY="5" orient="auto">
      <path d="M0,1.2 L9,5 L0,8.8" fill="none" stroke="#475569" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
    <clipPath id="hdrClip">
      <rect x="0" y="0" width="{width}" height="{header_h}"/>
    </clipPath>
  </defs>

  <!-- Pure White Canvas -->
  <rect x="0" y="0" width="{width}" height="{total_h}" fill="#FFFFFF"/>

  <!-- Full-Bleed Executive VPBank Header Banner (matches Business Flow & Theme Kit) -->
  <g clip-path="url(#hdrClip)">
    <rect x="0" y="0" width="{width}" height="{header_h}" fill="url(#hdrGrad)"/>
    {hdr_watermark}
  </g>
  <!-- Signature dual-tone top brand bar: 84% Emerald + 16% Crimson spark -->
  <rect x="0" y="0" width="{width}" height="6" fill="url(#topBrandBar)"/>

  {compass}
  <text x="104" y="48" font-size="25" font-weight="800" fill="#FFFFFF" letter-spacing="-0.3">Cash<tspan fill="#00D46A">Compass</tspan> — Business Sequence Diagram (Deliverable #6)</text>
  <text x="104" y="74" font-size="13" font-weight="500" fill="#C7E3D5">TEAM VINFINITY · HACK4BIZ S1 × VPBANK · High-Level Executive Banking Flow · BRD v3.0 / BF v3.3 · 4 Canonical Cases (SME0009 · SME1091 · SME0007 · SME1338)</text>

  <!-- Right-aligned Executive Pill Badge -->
  <rect x="{width - 348}" y="31" width="310" height="38" rx="19" fill="rgba(255,255,255,0.08)" stroke="rgba(0,210,106,0.5)" stroke-width="1.3"/>
  <circle cx="{width - 324}" cy="50" r="4.5" fill="#E31837"/>
  <text x="{width - 186}" y="54.5" text-anchor="middle" font-family="JetBrains Mono, Consolas, monospace" font-size="11.6" font-weight="700" fill="#E3F5EC">2 Decoupled Tracks · AI-Assisted</text>

  {"".join(bg_elems)}
  {"".join(lane_rects)}
  {"".join(lifelines)}
  {"".join(fg_elems)}
  {"".join(boxes_top)}
  {"".join(boxes_bot)}

  <!-- Legend Strip -->
  {legend_strip}

  <!-- Mandatory Case §6.4 & Art. 102(4) Law 32/2024 Footer -->
  <line x1="{margin_x}" y1="{footer_bar_y}" x2="{width - margin_x}" y2="{footer_bar_y}" stroke="#DCE5E0" stroke-width="1.2"/>
  <text x="{margin_x}" y="{footer_bar_y + 26}" font-size="12" font-weight="600" fill="#64748B">Advisory Only · Synthetic Data · Not a Credit Decision</text>
  <text x="{width - margin_x}" y="{footer_bar_y + 26}" text-anchor="end" font-size="12" font-weight="700" fill="#0B4F3A">CashCompass · Team VINfinity · Hack4Biz S1 × VPBank · Deliverable #6 · Page 1 / 1</text>
</svg>
"""
    return svg, width, total_h


def build_mermaid() -> str:
    return """%%{init: {
  "theme": "base",
  "themeVariables": {
    "fontFamily": "Plus Jakarta Sans, Segoe UI, sans-serif",
    "primaryColor": "#E3F5EC",
    "primaryTextColor": "#063729",
    "primaryBorderColor": "#063729",
    "secondaryColor": "#F3F0FF",
    "secondaryBorderColor": "#5B3FD3",
    "tertiaryColor": "#FDF8EC",
    "tertiaryBorderColor": "#C99A2E",
    "lineColor": "#0B4F3A",
    "actorBkg": "#063729",
    "actorTextColor": "#FFFFFF",
    "actorBorder": "#009B4D"
  }
}}%%
sequenceDiagram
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
        "<link rel='stylesheet' href='https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap'/>"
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
