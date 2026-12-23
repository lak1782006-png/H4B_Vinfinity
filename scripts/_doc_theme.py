"""Shared Full-Page A4 Dark VPBank Executive Cover & Theme Kit Interior CSS.

Used by `scripts/build_api_spec.py` (Deliverable #07) and
`scripts/build_prompt_engineering_doc.py` (Deliverable #08) to ensure 100%
visual parity with Team VINfinity's unified CashCompass Theme Kit.
"""

from __future__ import annotations

import base64
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORTRAIT_DIR = ROOT / "deliverables" / "00_Theme_Kit" / "portraits"

TEAM_MEMBERS = [
    ("01_xuan_quang.jpg", "PM", "Nguyễn Xuân Quang", "BRD · Strategy & Benchmark"),
    ("02_minh_quang.jpg", "PO", "Nguyễn Minh Quang", "Product Scope · Demo & UX"),
    ("03_ngoc_quan.jpg", "BA", "Nguyễn Ngọc Quân", "Business Flow · Use Cases"),
    ("04_anh_khoa.jpg", "DEV & QA", "Lê Anh Khoa", "Engine · AI Agent · Web MVP"),
]


def _portrait_data_uri(filename: str) -> str:
    path = PORTRAIT_DIR / filename
    if not path.exists():
        return ""
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def _compass_logo_svg(size: int = 34) -> str:
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 28 28" fill="none">'
        '<circle cx="14" cy="14" r="12.2" stroke="#00D26A" stroke-width="1.8"/>'
        '<path d="M14 4.5 L16.2 11.8 L23.5 14 L16.2 16.2 L14 23.5 L11.8 16.2 L4.5 14 L11.8 11.8 Z" '
        'stroke="#FFFFFF" stroke-width="1.4" fill="rgba(0,210,106,0.22)"/>'
        '<circle cx="14" cy="14" r="2.2" fill="#D81933"/>'
        "</svg>"
    )


def _compass_watermark_svg() -> str:
    return (
        '<svg class="cc-watermark" viewBox="0 0 400 400" fill="none">'
        '<circle cx="200" cy="200" r="184" stroke="#00D26A" stroke-width="2" />'
        '<circle cx="200" cy="200" r="160" stroke="#00D26A" stroke-width="1.2" stroke-dasharray="4 6" />'
        '<circle cx="200" cy="200" r="120" stroke="#00D26A" stroke-width="1.2" />'
        '<circle cx="200" cy="200" r="14" stroke="#00D26A" stroke-width="2" />'
        '<path d="M200 22 L222 178 L378 200 L222 222 L200 378 L178 222 L22 200 L178 178 Z" '
        'stroke="#00D26A" stroke-width="1.8" fill="rgba(0,210,106,0.08)" />'
        "</svg>"
    )


def build_shared_css(deliverable_footer_label: str) -> str:
    """Return complete print CSS for full-bleed covers + Theme Kit interior pages."""
    return f"""
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    @page {{
      size: A4 portrait;
      margin: 15mm 12mm 16mm 12mm;
      @top-left {{
        content: "CashCompass · {html.escape(deliverable_footer_label)}";
        font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
        font-size: 7pt;
        font-weight: 600;
        color: #64748B;
      }}
      @top-right {{
        content: "Team VINfinity · Hack4Biz S1 × VPBank";
        font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
        font-size: 7pt;
        font-weight: 700;
        color: #008A43;
      }}
      @bottom-left {{
        content: "Advisory Only · Synthetic Data · Not a Credit Decision";
        font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
        font-size: 6.8pt;
        font-weight: 600;
        color: #64748B;
      }}
      @bottom-right {{
        content: "{html.escape(deliverable_footer_label)} · Page " counter(page) " / " counter(pages);
        font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
        font-size: 7pt;
        font-weight: 700;
        color: #063729;
      }}
    }}

    @page fullbleed {{
      size: A4 portrait;
      margin: 0;
      background: #031912;
      @top-left {{ content: none; }}
      @top-right {{ content: none; }}
      @bottom-left {{ content: none; }}
      @bottom-right {{ content: none; }}
    }}

    :root {{
      --forest-950: #031912;
      --forest: #063729;
      --slate: #0B4F3A;
      --emerald: #009B4D;
      --emerald-bright: #00D26A;
      --mint-100: #E3F5EC;
      --mint-50: #F2FAF6;
      --crimson: #C8102E;
      --crimson-bg: #FEF2F4;
      --gold: #C99A2E;
      --gold-bg: #FDF8EC;
      --ink: #0F172A;
      --muted: #64748B;
      --border: #DCE5E0;
    }}

    * {{
      box-sizing: border-box;
      -webkit-print-color-adjust: exact !important;
      print-color-adjust: exact !important;
    }}

    html, body {{
      margin: 0;
      padding: 0;
      font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
      color: var(--ink);
      font-size: 8pt;
      line-height: 1.44;
      background: #FFFFFF;
      font-variant-numeric: tabular-nums;
    }}

    /* ================= FULL-PAGE A4 DARK COVERS ================= */
    .cc-cover-page {{
      page: fullbleed;
      position: relative;
      width: 100%;
      height: 297mm;
      background: radial-gradient(circle at 75% 42%, #0C4F38 0%, #052D20 46%, #031912 100%);
      overflow: hidden;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      padding: 10mm 13mm 8mm 13mm;
      color: #FFFFFF;
      break-after: page;
      page-break-after: always;
    }}
    .cc-back-page {{
      page: fullbleed;
      position: relative;
      width: 100%;
      height: 297mm;
      background: radial-gradient(circle at 50% 34%, #0C4F38 0%, #052D20 48%, #031912 100%);
      overflow: hidden;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      padding: 8.5mm 12.5mm 9mm 12.5mm;
      color: #FFFFFF;
      break-before: page;
      page-break-before: always;
    }}

    .cc-accent-bar {{
      position: absolute;
      left: 0; right: 0; height: 2.4mm;
      display: flex; z-index: 10;
    }}
    .cc-accent-bar.top {{ top: 0; }}
    .cc-accent-bar.bottom {{ bottom: 0; }}
    .cc-accent-bar .g {{ flex: 80; background: linear-gradient(90deg, #009B4D 0%, #00D26A 100%); }}
    .cc-accent-bar .r {{ flex: 20; background: #D81933; }}

    .cc-grid-overlay {{
      position: absolute; inset: 0;
      background-image:
        linear-gradient(to right, rgba(0, 210, 106, 0.06) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(0, 210, 106, 0.06) 1px, transparent 1px);
      background-size: 11.5mm 11.5mm;
      pointer-events: none;
    }}
    .cc-tiles {{ position: absolute; inset: 0; pointer-events: none; }}
    .cc-tile {{ position: absolute; width: 11.5mm; height: 11.5mm; background: rgba(0, 210, 106, 0.065); }}
    .cc-tile.soft {{ background: rgba(0, 210, 106, 0.032); }}
    .cc-tile.mid {{ background: rgba(0, 210, 106, 0.11); }}

    .cc-card-glow {{
      position: absolute; left: 50%; top: 112mm; transform: translateX(-50%);
      width: 170mm; height: 105mm;
      background: radial-gradient(circle, rgba(0, 210, 106, 0.24) 0%, rgba(0, 210, 106, 0) 70%);
      pointer-events: none; z-index: 1;
    }}
    .cc-watermark {{
      position: absolute; right: -28mm; top: 24mm;
      width: 132mm; height: 132mm; opacity: 0.095; pointer-events: none;
    }}
    .cc-back-page .cc-watermark {{
      right: auto; left: 50%; top: 26mm; transform: translateX(-50%);
      width: 138mm; height: 138mm; opacity: 0.08;
    }}

    /* Cover Header */
    .cc-header {{
      position: relative; z-index: 3;
      display: flex; align-items: center; justify-content: space-between;
    }}
    .cc-back-page .cc-header {{
      padding-bottom: 4mm;
      border-bottom: 1px solid rgba(134, 239, 172, 0.18);
    }}
    .cc-brand-row {{ display: flex; align-items: center; gap: 3mm; }}
    .cc-brand-name {{ font-size: 18pt; font-weight: 800; color: #FFFFFF; letter-spacing: -0.025em; }}
    .cc-brand-name b {{ color: #00D26A; font-weight: 800; }}
    .cc-comp-badge {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 7.8pt; font-weight: 700; color: #86EFAC;
      letter-spacing: 0.06em; text-transform: uppercase;
      padding: 1.8mm 3.8mm; border-radius: 999px;
      background: rgba(255, 255, 255, 0.06);
      border: 1px solid rgba(134, 239, 172, 0.25);
    }}
    .cc-end-tag {{
      display: inline-flex; align-items: center; gap: 2mm;
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 7.8pt; font-weight: 700; color: #7BF1A8; letter-spacing: 0.06em;
    }}
    .cc-end-dot {{ width: 2mm; height: 2mm; border-radius: 50%; background: #00E676; }}

    /* Front Cover Hero */
    .cc-hero-block {{
      position: relative; z-index: 3;
      display: flex; flex-direction: column; gap: 3mm;
      margin-top: 3mm;
    }}
    .cc-eyebrow {{
      display: inline-flex; align-items: center; gap: 2mm; align-self: flex-start;
      padding: 1.5mm 3.6mm; border-radius: 999px;
      background: rgba(0, 210, 106, 0.13);
      border: 1px solid rgba(0, 210, 106, 0.34);
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 8pt; font-weight: 700; color: #7BF1A8; letter-spacing: 0.06em;
    }}
    .cc-eyebrow-dot {{
      width: 2mm; height: 2mm; border-radius: 50%;
      background: #00E676; box-shadow: 0 0 8px rgba(0, 230, 118, 0.8);
    }}
    .cc-doc-title {{
      font-size: 35pt; line-height: 1.05; font-weight: 800;
      letter-spacing: -0.035em; color: #FFFFFF; margin: 0;
    }}
    .cc-doc-title span {{ color: #00D26A; }}
    .cc-doc-desc {{
      font-size: 10.6pt; line-height: 1.48; color: #B5D2C5;
      font-weight: 500; max-width: 174mm; margin: 0;
    }}
    .cc-doc-desc strong {{ color: #FFFFFF; font-weight: 700; }}
    .cc-pill-row {{ display: flex; flex-wrap: wrap; gap: 2.5mm; margin-top: 1mm; }}
    .cc-pill {{
      display: inline-flex; align-items: center; gap: 1.8mm;
      padding: 1.6mm 3.6mm; border-radius: 999px;
      background: rgba(255, 255, 255, 0.07);
      border: 1px solid rgba(134, 239, 172, 0.24);
      font-size: 8.6pt; font-weight: 700; color: #E6FAF0;
    }}
    .cc-pill i {{ width: 1.6mm; height: 1.6mm; border-radius: 50%; background: #00D26A; display: inline-block; }}

    /* White Floating Card (Front & Back) */
    .cc-card-wrap {{
      position: relative; z-index: 3; width: 100%;
      background: #FFFFFF; border-radius: 5.5mm;
      border: 1px solid rgba(255, 255, 255, 0.9);
      box-shadow: 0 18px 42px -10px rgba(0, 0, 0, 0.55), 0 0 0 1px rgba(0, 210, 106, 0.2);
      padding: 4.5mm 5mm;
      display: flex; flex-direction: column; gap: 3mm;
      color: var(--ink);
    }}
    .cc-card-header {{
      background: linear-gradient(135deg, #063729 0%, #0E5438 100%);
      border-radius: 3.5mm; padding: 3.2mm 4.5mm;
      display: flex; align-items: center; justify-content: space-between; color: #FFFFFF;
    }}
    .cc-card-header-left {{ display: flex; align-items: center; gap: 2.5mm; font-size: 10.6pt; font-weight: 700; }}
    .cc-header-badge {{
      padding: 1.2mm 3mm; border-radius: 999px;
      background: rgba(0, 210, 106, 0.18); border: 1px solid rgba(134, 239, 172, 0.35);
      font-size: 8pt; font-weight: 700; color: #BBF7D0;
      font-family: "JetBrains Mono", "Consolas", monospace;
    }}
    .cc-cover-kpi-row {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 3mm; }}
    .cc-cover-kpi {{
      border-radius: 3.5mm; padding: 2.8mm 3.5mm;
      border: 1px solid #D5EAE0; background: #EEF8F2;
    }}
    .cc-cover-kpi.accent {{ background: #FDF8EC; border-color: #ECD9A7; }}
    .cc-cover-kpi.danger {{ background: #FDF2F4; border-color: #F6CDD5; }}
    .cc-cover-kpi-label {{
      font-size: 7.4pt; font-weight: 700; color: #475569;
      text-transform: uppercase; letter-spacing: 0.04em;
    }}
    .cc-cover-kpi-val {{
      font-size: 14pt; font-weight: 800; color: #063729;
      margin-top: 0.8mm; letter-spacing: -0.02em;
    }}
    .cc-cover-kpi.accent .cc-cover-kpi-val {{ color: #8A5D0A; }}
    .cc-cover-kpi.danger .cc-cover-kpi-val {{ color: #C8102E; }}
    .cc-cover-kpi-sub {{ font-size: 7.6pt; color: #64748B; font-weight: 600; margin-top: 0.5mm; }}

    /* Front Cover Mini Preview Table inside White Card */
    .cc-preview-grid {{
      display: grid; grid-template-columns: 1fr 1fr; gap: 2.4mm;
    }}
    .cc-preview-item {{
      border-radius: 3mm; padding: 2.4mm 3.2mm;
      background: #F8FCFA; border: 1px solid #DCEEE4;
      display: flex; flex-direction: column; gap: 0.8mm;
    }}
    .cc-preview-top {{
      display: flex; align-items: center; justify-content: space-between; gap: 2mm;
    }}
    .cc-preview-code {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 6.9pt; font-weight: 700; color: #063729;
    }}
    .cc-preview-tag {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 6.4pt; font-weight: 800; color: #FFFFFF;
      background: #009B4D; padding: 0.5mm 2mm; border-radius: 99px;
      white-space: nowrap; flex-shrink: 0;
    }}
    .cc-preview-tag.post {{ background: #1D5FA7; }}
    .cc-preview-tag.ai {{ background: #5B3FD3; }}
    .cc-preview-tag.gov {{ background: #A67C1E; }}
    .cc-preview-desc {{ font-size: 7.5pt; color: #475569; font-weight: 500; line-height: 1.32; }}

    /* 3 Authority Pillars */
    .cc-pillars {{
      position: relative; z-index: 3;
      display: grid; grid-template-columns: repeat(3, 1fr); gap: 3.2mm;
    }}
    .cc-pillar {{
      border-radius: 3.5mm;
      background: rgba(255, 255, 255, 0.055);
      border: 1px solid rgba(134, 239, 172, 0.18);
      padding: 3.5mm 4mm;
      position: relative; overflow: hidden;
    }}
    .cc-pillar::before {{
      content: ""; position: absolute; top: 0; left: 0; right: 0; height: 0.9mm;
      background: #00C462;
    }}
    .cc-pillar.ai::before {{ background: #8B72F6; }}
    .cc-pillar.hitl::before {{ background: #EAB308; }}
    .cc-p-tag {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 7.2pt; font-weight: 700; letter-spacing: 0.06em; color: #7BF1A8;
    }}
    .cc-pillar.ai .cc-p-tag {{ color: #C4B5FD; }}
    .cc-pillar.hitl .cc-p-tag {{ color: #FDE047; }}
    .cc-p-title {{ font-size: 10pt; font-weight: 800; color: #FFFFFF; margin-top: 1.2mm; }}
    .cc-p-desc {{ font-size: 8.2pt; line-height: 1.42; color: #A6C3B7; margin-top: 1mm; font-weight: 500; }}

    /* Cover Bottom Boundary + Footer */
    .cc-bottom-section {{
      position: relative; z-index: 3;
      display: flex; flex-direction: column; gap: 3mm;
    }}
    .cc-boundary {{
      border-radius: 3mm;
      background: rgba(255, 255, 255, 0.045);
      border: 1px solid rgba(255, 255, 255, 0.12);
      border-left: 1.1mm solid #D81933;
      padding: 2.8mm 4mm;
      font-size: 8.2pt; line-height: 1.46; color: #C2D9CE;
    }}
    .cc-boundary strong {{ color: #FFFFFF; font-weight: 800; }}
    .cc-footer {{
      border-top: 1px solid rgba(134, 239, 172, 0.18);
      padding-top: 3mm;
      display: flex; align-items: center; justify-content: space-between;
      font-size: 7.8pt; color: #8FB3A4; font-weight: 600;
      white-space: nowrap;
    }}
    .cc-footer-team {{ display: flex; align-items: center; gap: 2.5mm; }}
    .cc-avatar-stack {{ display: inline-flex; align-items: center; }}
    .cc-avatar-stack img {{
      width: 7.2mm; height: 7.2mm; border-radius: 50%;
      object-fit: cover; object-position: center 20%;
      border: 0.5mm solid #031912; box-shadow: 0 0 0 0.3mm rgba(0, 210, 106, 0.55);
      margin-left: -1.8mm; background: #D1D5DB;
    }}
    .cc-avatar-stack img:first-child {{ margin-left: 0; }}
    .cc-footer-left strong {{ color: #E2F8EC; font-weight: 700; }}
    .cc-footer-right {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 7.8pt; color: #7BF1A8; font-weight: 700;
    }}

    /* Back Cover Closing Hero & Team Roster */
    .cc-closing-hero {{
      position: relative; z-index: 3;
      display: flex; flex-direction: column; align-items: center; text-align: center;
      gap: 2.4mm;
    }}
    .cc-emblem {{
      width: 14.5mm; height: 14.5mm; border-radius: 4mm;
      background: rgba(0, 210, 106, 0.12);
      border: 1.5px solid rgba(0, 210, 106, 0.38);
      display: flex; align-items: center; justify-content: center;
    }}
    .cc-closing-title {{
      font-size: 26pt; line-height: 1.1; font-weight: 800;
      letter-spacing: -0.03em; color: #FFFFFF; max-width: 165mm;
    }}
    .cc-closing-title span {{ color: #00D26A; display: block; }}
    .cc-closing-sub {{
      font-size: 9.8pt; line-height: 1.48; color: #B5D2C5;
      font-weight: 500; max-width: 155mm;
    }}
    .cc-summary-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 3mm; }}
    .cc-stat-box {{
      border-radius: 3.2mm; padding: 2.8mm 3.5mm;
      background: #F4FAF7; border: 1px solid #D4E9DE;
      display: flex; flex-direction: column; gap: 0.7mm;
    }}
    .cc-stat-box.accent {{ background: #FDF8EC; border-color: #ECD9A7; }}
    .cc-stat-label {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 7.2pt; font-weight: 700; color: #475569;
      text-transform: uppercase; letter-spacing: 0.05em;
    }}
    .cc-stat-val {{ font-size: 12.2pt; font-weight: 800; color: #063729; letter-spacing: -0.02em; }}
    .cc-stat-box.accent .cc-stat-val {{ color: #8A5D0A; }}
    .cc-stat-sub {{ font-size: 8.2pt; color: #475569; font-weight: 500; }}
    .cc-link-strip {{
      display: flex; align-items: center; justify-content: space-between;
      padding: 2.8mm 4mm; border-radius: 3mm;
      background: #ECF7F1; border: 1px solid #CBE4D6;
      font-size: 8.2pt; font-weight: 700; color: #063729;
    }}
    .cc-link-strip span {{ font-family: "JetBrains Mono", "Consolas", monospace; color: #008A43; }}

    .cc-team-section {{ position: relative; z-index: 3; display: flex; flex-direction: column; gap: 2.5mm; }}
    .cc-team-label {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 7.8pt; font-weight: 700; color: #7BF1A8;
      letter-spacing: 0.08em; text-transform: uppercase; text-align: center;
    }}
    .cc-team-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 2.8mm; }}
    .cc-member {{
      border-radius: 4mm;
      background: linear-gradient(180deg, rgba(255, 255, 255, 0.085) 0%, rgba(255, 255, 255, 0.04) 100%);
      border: 1px solid rgba(134, 239, 172, 0.24);
      padding: 3.5mm 2.5mm 3.2mm 2.5mm;
      display: flex; flex-direction: column; align-items: center; gap: 1mm;
      text-align: center;
    }}
    .cc-m-photo-wrap {{
      width: 20mm; height: 20mm; border-radius: 50%; padding: 0.8mm;
      background: linear-gradient(135deg, #00E676 0%, #0B6B46 100%);
    }}
    .cc-m-photo {{
      width: 100%; height: 100%; border-radius: 50%;
      object-fit: cover; object-position: center 18%;
      display: block; border: 0.5mm solid #042017;
    }}
    .cc-m-role {{
      position: relative; z-index: 2; margin-top: -3.2mm;
      display: inline-block;
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 6.5pt; font-weight: 800; color: #031912;
      background: #00D26A; padding: 0.5mm 2.2mm; border-radius: 999px;
      letter-spacing: 0.05em; border: 0.5mm solid #07281D;
    }}
    .cc-m-name {{ font-size: 9pt; font-weight: 800; color: #FFFFFF; margin-top: 1mm; line-height: 1.2; }}
    .cc-m-scope {{ font-size: 7.2pt; color: #9EC0B2; line-height: 1.3; font-weight: 500; }}

    /* ================= TABLE OF CONTENTS PAGE ================= */
    .cc-toc-box {{
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-top: 3.5px solid var(--forest);
      border-radius: 8px;
      padding: 14px 18px 16px;
      margin-bottom: 12px;
    }}
    .cc-toc-kicker {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 7pt; font-weight: 700; color: var(--emerald);
      letter-spacing: 0.08em; text-transform: uppercase;
    }}
    .cc-toc-title {{
      font-size: 16pt; font-weight: 800; color: var(--forest);
      margin: 2px 0 6px; letter-spacing: -0.02em;
    }}
    .cc-toc-sub {{
      font-size: 8pt; color: var(--muted); margin: 0 0 12px;
    }}
    .cc-toc-list {{
      list-style: none; padding: 0; margin: 0;
    }}
    .cc-toc-item {{
      display: flex; align-items: baseline; gap: 10px;
      padding: 6.5px 4px;
      border-bottom: 1px dotted #CBD5E1;
      break-inside: avoid;
    }}
    .cc-toc-item:last-child {{ border-bottom: none; }}
    .cc-toc-num {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 8.2pt; font-weight: 800; color: var(--emerald);
      min-width: 24px;
    }}
    .cc-toc-main {{ flex: 1; }}
    .cc-toc-name {{
      font-size: 8.8pt; font-weight: 800; color: var(--forest);
      text-decoration: none;
    }}
    .cc-toc-desc {{
      font-size: 7.3pt; color: var(--muted); margin-top: 1.5px;
    }}
    .cc-toc-tag {{
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 6.5pt; font-weight: 700; color: var(--slate);
      background: var(--mint-50); border: 1px solid var(--border);
      padding: 1.5px 7px; border-radius: 99px; white-space: nowrap;
    }}

    /* ================= INTERIOR THEME KIT TYPOGRAPHY ================= */
    h2 {{
      font-size: 10.6pt;
      color: var(--forest);
      border-left: 4px solid var(--emerald);
      padding: 2px 0 2px 9px;
      margin: 12px 0 6px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    h3 {{
      font-size: 8.5pt;
      color: var(--slate);
      margin: 8px 0 3.5px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    p {{ margin: 2.5px 0 4.5px; }}
    ul {{ margin: 2.5px 0 5px; padding-left: 16px; }}
    li {{ margin-bottom: 2px; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 3.5px 0 7px;
      font-size: 7pt;
    }}
    tr {{ break-inside: avoid; page-break-inside: avoid; }}
    th {{
      background: var(--forest);
      color: #FFFFFF;
      text-align: left;
      padding: 3.6px 5.2px;
      border: 1px solid var(--forest);
      font-weight: 700;
    }}
    td {{
      border: 1px solid var(--border);
      padding: 3.1px 5.2px;
      vertical-align: top;
      word-break: break-word;
    }}
    td.nowrap-code {{ word-break: normal; overflow-wrap: break-word; white-space: nowrap; }}
    td.nowrap-code code {{ white-space: nowrap; }}
    tr:nth-child(even) td {{ background: #F8FCFA; }}
    td.center {{ text-align: center; }}
    td.mono {{ font-family: "JetBrains Mono", "Consolas", monospace; }}
    code {{
      font-family: "JetBrains Mono", "Consolas", "Courier New", monospace;
      font-size: 6.7pt;
      background: var(--mint-50);
      padding: 0.5px 3px;
      border-radius: 3px;
      color: #063729;
      border: 0.5px solid #DCE5E0;
    }}
    code.wrap-code {{ overflow-wrap: anywhere; word-break: break-all; }}
    .callout {{
      background: var(--gold-bg);
      border: 1px solid #E5CC8F;
      border-left: 3.8px solid var(--gold);
      border-radius: 6px;
      padding: 6.5px 9.5px;
      font-size: 7.4pt;
      margin: 6px 0 8px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .callout.danger {{
      background: var(--crimson-bg);
      border-color: #E7B8BF;
      border-left-color: var(--crimson);
    }}
    .callout.info {{
      background: var(--mint-50);
      border-color: #B7DEC9;
      border-left-color: var(--emerald);
    }}
    .page-break {{ page-break-before: always; break-before: page; }}
    .small {{ font-size: 6.9pt; color: var(--muted); }}
    .muted-note {{ font-size: 6.8pt; color: var(--muted); margin: 2px 0 5px; }}
"""


def render_front_cover(
    *,
    eyebrow: str,
    title_line1: str,
    title_line2: str,
    subtitle_body: str,
    pills: list[str],
    card_title: str,
    card_badge: str,
    preview_items: list[tuple[str, str, str, str]],
    kpis: list[tuple[str, str, str, str]],
    pillars: list[tuple[str, str, str, str]],
    footer_doc_label: str,
) -> str:
    """Render Full-Page A4 Dark VPBank Executive Front Cover."""
    pill_html = "".join(f'<span class="cc-pill"><i></i>{html.escape(p)}</span>' for p in pills)
    preview_html = "".join(
        '<div class="cc-preview-item">'
        '<div class="cc-preview-top">'
        f'<span class="cc-preview-code">{html.escape(code)}</span>'
        f'<span class="cc-preview-tag {html.escape(tag_cls)}">{html.escape(tag_txt)}</span>'
        "</div>"
        f'<div class="cc-preview-desc">{html.escape(desc)}</div>'
        "</div>"
        for code, tag_cls, tag_txt, desc in preview_items
    )
    kpi_html = "".join(
        f'<div class="cc-cover-kpi {html.escape(cls)}">'
        f'<div class="cc-cover-kpi-label">{html.escape(lbl)}</div>'
        f'<div class="cc-cover-kpi-val">{html.escape(val)}</div>'
        f'<div class="cc-cover-kpi-sub">{html.escape(sub)}</div>'
        "</div>"
        for cls, lbl, val, sub in kpis
    )
    pillar_html = "".join(
        f'<div class="cc-pillar {html.escape(cls)}">'
        f'<div class="cc-p-tag">{html.escape(tag)}</div>'
        f'<div class="cc-p-title">{html.escape(title)}</div>'
        f'<div class="cc-p-desc">{html.escape(desc)}</div>'
        "</div>"
        for cls, tag, title, desc in pillars
    )
    avatar_imgs = "".join(
        f'<img src="{_portrait_data_uri(fname)}" alt="{html.escape(name)}" />'
        for fname, _, name, _ in TEAM_MEMBERS
        if _portrait_data_uri(fname)
    )

    return f"""
  <section class="cc-cover-page">
    <div class="cc-accent-bar top"><div class="g"></div><div class="r"></div></div>
    <div class="cc-grid-overlay"></div>
    <div class="cc-tiles">
      <div class="cc-tile mid" style="left:0;top:11.5mm;"></div>
      <div class="cc-tile soft" style="left:11.5mm;top:11.5mm;"></div>
      <div class="cc-tile" style="left:0;top:23mm;"></div>
      <div class="cc-tile soft" style="left:23mm;top:34.5mm;"></div>
      <div class="cc-tile" style="right:11.5mm;top:11.5mm;"></div>
      <div class="cc-tile soft" style="right:0;top:23mm;"></div>
      <div class="cc-tile mid" style="left:0;bottom:34.5mm;"></div>
      <div class="cc-tile soft" style="left:11.5mm;bottom:23mm;"></div>
      <div class="cc-tile" style="right:11.5mm;bottom:23mm;"></div>
      <div class="cc-tile soft" style="right:0;bottom:11.5mm;"></div>
    </div>
    <div class="cc-card-glow"></div>
    {_compass_watermark_svg()}

    <div class="cc-header">
      <div class="cc-brand-row">
        {_compass_logo_svg(32)}
        <span class="cc-brand-name">Cash<b>Compass</b></span>
      </div>
      <div class="cc-comp-badge">Hack4Biz S1 · Round 2 · VPBank</div>
    </div>

    <div class="cc-hero-block">
      <div class="cc-eyebrow">
        <span class="cc-eyebrow-dot"></span>
        {html.escape(eyebrow)}
      </div>
      <div class="cc-doc-title">
        {html.escape(title_line1)}<br/><span>{html.escape(title_line2)}</span>
      </div>
      <p class="cc-doc-desc">
        <strong>Decode your cashflow. Own every capital decision.</strong> {html.escape(subtitle_body)}
      </p>
      <div class="cc-pill-row">{pill_html}</div>
    </div>

    <div class="cc-card-wrap">
      <div class="cc-card-header">
        <div class="cc-card-header-left">
          <svg width="16" height="16" viewBox="0 0 20 20" fill="none">
            <path d="M4 10.5 L8 14.5 L16 6.5" stroke="#86EFAC" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          {html.escape(card_title)}
        </div>
        <div class="cc-header-badge">{html.escape(card_badge)}</div>
      </div>
      <div class="cc-preview-grid">{preview_html}</div>
      <div class="cc-cover-kpi-row">{kpi_html}</div>
    </div>

    <div class="cc-pillars">{pillar_html}</div>

    <div class="cc-bottom-section">
      <div class="cc-boundary">
        <strong>Decision Boundary (Advisory Only):</strong> CashCompass forecasts liquidity, compares financing options, and prepares advisory packs. It <strong>never</strong> approves loans, sets binding interest rates, signs credit contracts, or disburses funds. All figures derive from synthetic competition data unless cited as public market sources.
      </div>
      <div class="cc-footer">
        <div class="cc-footer-team">
          <div class="cc-avatar-stack">{avatar_imgs}</div>
          <div class="cc-footer-left"><strong>Team VINfinity</strong> · {html.escape(footer_doc_label)}</div>
        </div>
        <div class="cc-footer-right">VPBANK WORKING CAPITAL CASE · DEC 2026</div>
      </div>
    </div>
  </section>
"""


def render_back_cover(
    *,
    end_tag: str,
    closing_sub: str,
    signoff_title: str,
    signoff_badge: str,
    stats: list[tuple[str, str, str, str]],
    right_strip_label: str,
    right_strip_val: str,
) -> str:
    """Render Full-Page A4 Dark VPBank Executive Back Cover with Team VINfinity roster."""
    stat_html = "".join(
        f'<div class="cc-stat-box {html.escape(cls)}">'
        f'<div class="cc-stat-label">{html.escape(lbl)}</div>'
        f'<div class="cc-stat-val">{html.escape(val)}</div>'
        f'<div class="cc-stat-sub">{html.escape(sub)}</div>'
        "</div>"
        for cls, lbl, val, sub in stats
    )
    roster_html = "".join(
        '<div class="cc-member">'
        f'<div class="cc-m-photo-wrap"><img class="cc-m-photo" src="{_portrait_data_uri(fname)}" alt="{html.escape(name)}" /></div>'
        f'<span class="cc-m-role">{html.escape(role)}</span>'
        f'<div class="cc-m-name">{html.escape(name)}</div>'
        f'<div class="cc-m-scope">{html.escape(scope)}</div>'
        "</div>"
        for fname, role, name, scope in TEAM_MEMBERS
    )

    return f"""
  <section class="cc-back-page">
    <div class="cc-grid-overlay"></div>
    <div class="cc-tiles">
      <div class="cc-tile mid" style="left:0;top:11.5mm;"></div>
      <div class="cc-tile soft" style="left:11.5mm;top:11.5mm;"></div>
      <div class="cc-tile" style="right:0;top:23mm;"></div>
      <div class="cc-tile soft" style="right:11.5mm;top:11.5mm;"></div>
      <div class="cc-tile mid" style="left:0;bottom:34.5mm;"></div>
      <div class="cc-tile soft" style="left:11.5mm;bottom:23mm;"></div>
      <div class="cc-tile" style="right:11.5mm;bottom:23mm;"></div>
      <div class="cc-tile soft" style="right:0;bottom:11.5mm;"></div>
    </div>
    <div class="cc-card-glow"></div>
    {_compass_watermark_svg()}

    <div class="cc-header">
      <div class="cc-end-tag"><span class="cc-end-dot"></span>{html.escape(end_tag)}</div>
      <div class="cc-comp-badge">HACK4BIZ S1 · ROUND 2 · VPBANK</div>
    </div>

    <div class="cc-closing-hero">
      <div class="cc-emblem">{_compass_logo_svg(34)}</div>
      <div class="cc-brand-name">Cash<b>Compass</b></div>
      <div class="cc-closing-title">
        Decode your cashflow.
        <span>Own every capital decision.</span>
      </div>
      <div class="cc-closing-sub">{html.escape(closing_sub)}</div>
    </div>

    <div class="cc-card-wrap">
      <div class="cc-card-header">
        <div class="cc-card-header-left">
          <svg width="16" height="16" viewBox="0 0 20 20" fill="none">
            <path d="M4 10.5 L8 14.5 L16 6.5" stroke="#86EFAC" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          {html.escape(signoff_title)}
        </div>
        <div class="cc-header-badge">{html.escape(signoff_badge)}</div>
      </div>
      <div class="cc-summary-grid">{stat_html}</div>
      <div class="cc-link-strip">
        <div>Interactive Web MVP: <span>h4-b-vinfinity.vercel.app</span></div>
        <div>{html.escape(right_strip_label)}: <span>{html.escape(right_strip_val)}</span></div>
      </div>
    </div>

    <div class="cc-team-section">
      <div class="cc-team-label">Prepared by Team VINfinity</div>
      <div class="cc-team-grid">{roster_html}</div>
    </div>

    <div class="cc-bottom-section">
      <div class="cc-boundary">
        <strong>Advisory Only · Synthetic Competition Data · Not a Credit Decision System.</strong> CashCompass supports Stages 2–5 only; VPBank retains all credit appraisal, lending decisions, signing, and disbursement.
      </div>
      <div class="cc-footer">
        <div class="cc-footer-left"><strong>Thank you for reviewing CashCompass</strong> · Working-Capital Financing Advisor</div>
        <div class="cc-footer-right">TEAM VINFINITY · DEC 2026</div>
      </div>
    </div>

    <div class="cc-accent-bar bottom"><div class="g"></div><div class="r"></div></div>
  </section>
"""


def render_toc_page(
    *,
    kicker: str,
    title: str,
    subtitle: str,
    items: list[tuple[str, str, str, str, str]],
    meta_callout_title: str,
    meta_callout_body: str,
) -> str:
    """Render a dedicated Executive Table of Contents page (Page 2)."""
    rows = "".join(
        '<li class="cc-toc-item">'
        f'<span class="cc-toc-num">{html.escape(num)}</span>'
        '<div class="cc-toc-main">'
        f'<a class="cc-toc-name" href="#{html.escape(anchor)}">{html.escape(name)}</a>'
        f'<div class="cc-toc-desc">{html.escape(desc)}</div>'
        "</div>"
        f'<span class="cc-toc-tag">{html.escape(tag)}</span>'
        "</li>"
        for num, anchor, name, desc, tag in items
    )
    return f"""
  <section class="cc-toc-page">
    <div class="cc-toc-box">
      <div class="cc-toc-kicker">{html.escape(kicker)}</div>
      <div class="cc-toc-title">{html.escape(title)}</div>
      <p class="cc-toc-sub">{html.escape(subtitle)}</p>
      <ul class="cc-toc-list">{rows}</ul>
    </div>
    <div class="callout info">
      <strong>{html.escape(meta_callout_title)}:</strong> {html.escape(meta_callout_body)}
    </div>
  </section>
  <div class="page-break"></div>
"""
