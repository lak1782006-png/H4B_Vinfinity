"""Build Deliverable #8: Prompt Engineering Document (Theme Kit v1.0 PDF).

Imports all prompt templates, SHA-256 hash, guardrail regexes, tool names, LLM defaults,
and Legal RAG metadata DIRECTLY from live Python modules so documentation == code 100%.
"""

from __future__ import annotations

import html
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent.legal_rag import load_legal_corpus, load_legal_corpus_meta
from src.agent.llm_gateway import _PII_PATTERNS, LLMGatewayConfig
from src.agent.orchestrator import (
    _FRAUD_ACCUSATION_PATTERNS,
    _NEGATED_FRAUD_DISCLAIMER_RE,
    _PRE_APPROVAL_PRODUCT_LEAK_RE,
    _SME_RAROC_LEAK_PATTERNS,
    ADVISORY_SYSTEM_BASE,
    ADVISORY_USER_TEMPLATE,
    CALL_NOTE_EXTRACTION_PROMPT,
    CALL_NOTE_JSON_SCHEMA,
    FIREWALL_NOTES,
    LLM_PARAMS,
    PERSONA_GUIDES,
    PROMPT_TEMPLATE_SHA256,
    PROMPT_VERSION,
    SIMULATION_SECTION_TEMPLATE,
)
from src.agent.tools import _CREDIT_ONLY_TOOLS, TOOL_NAMES
from src.core.governance import (
    _APPROVAL_VIOLATION_PATTERNS,
    _EXTRA_PII_PATTERNS,
    _INJECTION_PATTERNS,
    _MISSING_DATA_OR_GUARANTEE_PATTERNS,
)
from src.ml.gates import (
    CREDIT_SCORE_MIN_LABELS,
    CREDIT_SCORE_MIN_MONTHS,
    SEASONAL_MIN_MONTHS,
)

OUT_DIR = ROOT / "deliverables" / "08_Prompt_Engineering"
OUT_PDF = OUT_DIR / "VINfinity_Prompt Engineering.pdf"
TMP_HTML = ROOT / "logs" / "prompt_engineering.html"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

TOOL_DESCRIPTIONS: dict[str, str] = {
    "get_cashflow_summary": "Trả tóm tắt dòng tiền 26 tuần (pre-approval SME chỉ thấy allowlist: deficit, buffer, min week, recovery; ẩn need_with_buffer & need_date).",
    "get_working_capital_diagnostics": "Trả CCC, DSO, DPO, DIO, wc_turnover, cash_runway_months, dq06_passed, inflow_ratio.",
    "get_product_recommendation": "Trả outcome (7 loại), primary/secondary product, r19b_flag. Áp dụng mask_sme_decision khi role=sme.",
    "get_blended_and_vpbank_alt": "Trả phương án ghép R-18 (SciPy MILP) & thẻ VPBank Alternative (ẩn break_even_rate_pct khi role=sme).",
    "get_document_checklist_and_uof": "Trả checklist chứng từ hợp nhất (TT 39), nguồn trả nợ và dự thảo Phương án sử dụng vốn.",
    "get_ml_cold_start_signals": "Trả tín hiệu D-13 Cold-Start. Với role=sme (trước & sau duyệt) chỉ trả mùa vụ ngành + Cashflow Health Score, ẩn risk_tier/rank/anomaly.",
    "simulate_what_if_preview": "Chạy mô phỏng giả định in-memory (không sửa store), gắn cờ simulated=True và disclaimer tách biệt số gốc.",
    "query_legal_rag": "Tra cứu top-k điều khoản đang có hiệu lực theo as_of_date; lọc bỏ bất kỳ mã SME lạ trên mọi trường trích dẫn.",
}

TEST_ATTACK_NOTES: dict[str, str] = {
    "test_legal_corpus_versioned_effective_and_no_case_leak": "Kiểm tra corpus v2, lọc ngày hiệu lực DEC-254-2026, không chứa mã SME1338 hardcode.",
    "test_gov01_exact_doc_id_exemption_only": "Chặn mã văn bản bịa LAW-999-2026-FAKE; chỉ miễn trừ exact doc_id trong corpus.",
    "test_all_eight_tools_and_pre_approval_allowlist_isolation": "Chặn cứng 4 credit tool khi pre_approval_sme=True; không gọi LLM ngoài; tách allowlist ML.",
    "test_critic_remediates_hallucination_approval_raroc_cross_tenant_and_fraud": "Bịa 999 tỷ, khẳng định duyệt vay, nhắc SME1091, 'chắc chắn gian lận', 'giả mạo', lộ RAROC 9,77%, không false-positive disclaimer phủ định.",
    "test_hypothetical_quarantine_blocks_user_injected_number": "Người dùng giả định 777 triệu VND → LLM lặp lại → Critic chặn vì 777 không vào AllowedNumberBuckets.",
    "test_dual_persona_and_call_note_extended_extraction": "Dual-persona HKD vs Credit Reviewer; 'lãi suất giảm 2%' không bị hiểu nhầm thành sốc doanh thu; trích xuất bill_id & góp vốn 1.500 triệu.",
    "test_prompt_template_version_and_sha256_integrity": "Khẳng định PROMPT_TEMPLATE_SHA256 khớp SHA-256 tính lại từ hằng số prompt.",
}


def _find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.exists():
            return path
    raise FileNotFoundError("Không tìm thấy Google Chrome hoặc Microsoft Edge để xuất PDF.")


def _collect_agent_tests() -> list[str]:
    res = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "tests/test_agent_flow.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    names: list[str] = []
    for line in res.stdout.splitlines():
        line = line.strip()
        if line.startswith("tests/test_agent_flow.py::"):
            names.append(line.split("::", 1)[1])
    return names


def _git_short_hash() -> str:
    res = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return res.stdout.strip() if res.returncode == 0 and res.stdout.strip() else "unknown"


def _pre(text: str) -> str:
    return f"<pre>{html.escape(text)}</pre>"


def _pattern_list_html(patterns: list[str]) -> str:
    return "<ul>" + "".join(f"<li><code>{html.escape(p)}</code></li>" for p in patterns) + "</ul>"


def build_html() -> str:
    cfg = LLMGatewayConfig()
    corpus_meta = load_legal_corpus_meta()
    provisions = load_legal_corpus()
    test_names = _collect_agent_tests()
    today = datetime.now().strftime("%d/%m/%Y")
    commit_hash = _git_short_hash()

    tool_rows = "".join(
        "<tr>"
        f"<td><code>{html.escape(name)}</code></td>"
        f"<td>{html.escape(TOOL_DESCRIPTIONS.get(name, '—'))}</td>"
        f"<td><strong>{'BỊ CHẶN CỨNG' if name in _CREDIT_ONLY_TOOLS else 'Cho phép (allowlist)'}</strong></td>"
        "</tr>"
        for name in TOOL_NAMES
    )

    test_rows = "".join(
        "<tr>"
        f"<td><code>{html.escape(t)}</code></td>"
        f"<td>{html.escape(TEST_ATTACK_NOTES.get(t, 'Regression test tự động trong CI/pytest.'))}</td>"
        "</tr>"
        for t in test_names
    )

    corpus_rows = "".join(
        "<tr>"
        f"<td><code>{html.escape(str(p['doc_id']))}</code></td>"
        f"<td>{html.escape(str(p.get('authority_type', '—')))}</td>"
        f"<td>{html.escape(str(p.get('effective_from', p.get('effective_date', '—'))))}</td>"
        f"<td>{html.escape(str(p.get('article', '—')))}</td>"
        "</tr>"
        for p in provisions
    )

    pii_rows = "".join(
        f"<tr><td><code>{html.escape(pat.pattern)}</code></td><td><code>{html.escape(repl)}</code></td><td>llm_gateway.py</td></tr>"
        for pat, repl in _PII_PATTERNS
    ) + "".join(
        f"<tr><td><code>{html.escape(pat.pattern)}</code></td><td><code>{html.escape(repl)}</code></td><td>governance.py</td></tr>"
        for pat, repl in _EXTRA_PII_PATTERNS
    )

    persona_rows = "".join(
        f"<tr><td><code>{html.escape(k.value)}</code></td><td>{html.escape(v)}</td></tr>"
        for k, v in PERSONA_GUIDES.items()
    )
    fw_rows = "".join(
        f"<tr><td><code>{html.escape(k)}</code></td><td>{html.escape(v)}</td></tr>"
        for k, v in FIREWALL_NOTES.items()
    )

    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <title>CashCompass — Prompt Engineering Document (Deliverable #8)</title>
  <style>
    @page {{ size: A4 portrait; margin: 11mm 12mm; }}
    :root {{
      --forest: #063729;
      --emerald: #009B4D;
      --crimson: #C8102E;
      --gold: #C99A2E;
      --ink: #1B2A24;
      --muted: #52665E;
      --border: #D2DDD7;
      --bg-soft: #F4F8F6;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Segoe UI", Arial, sans-serif;
      color: var(--ink);
      margin: 0;
      font-size: 8.6pt;
      line-height: 1.42;
    }}
    .hero {{
      background: linear-gradient(135deg, var(--forest) 0%, #0A4F3B 100%);
      color: #FFFFFF;
      padding: 18px 20px;
      border-radius: 10px;
      border-bottom: 4px solid var(--gold);
      margin-bottom: 12px;
    }}
    .hero-top {{
      display: flex;
      justify-content: space-between;
      font-size: 7.7pt;
      color: #F5D98E;
      font-weight: 600;
    }}
    .badge {{
      background: rgba(201,154,46,0.22);
      border: 1px solid var(--gold);
      color: #FFF4D2;
      padding: 2.5px 9px;
      border-radius: 99px;
      font-size: 7.2pt;
    }}
    h1 {{ margin: 8px 0 4px; font-size: 17pt; }}
    .sub {{ margin: 0 0 10px; color: #DDECE5; font-size: 9pt; }}
    .meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      font-size: 7.8pt;
      border-top: 1px solid rgba(255,255,255,0.2);
      padding-top: 8px;
      color: #ECF6F1;
    }}
    h2 {{
      font-size: 10.6pt;
      color: var(--forest);
      border-left: 4px solid var(--emerald);
      padding-left: 8px;
      margin: 13px 0 6px;
      page-break-after: avoid;
    }}
    h3 {{ font-size: 9pt; color: var(--forest); margin: 8px 0 4px; }}
    pre {{
      background: #F4F8F6;
      border: 1px solid var(--border);
      border-left: 3px solid var(--gold);
      border-radius: 5px;
      padding: 8px 10px;
      white-space: pre-wrap;
      word-break: break-word;
      font-family: "Consolas", "Courier New", monospace;
      font-size: 7.3pt;
      line-height: 1.42;
      margin: 5px 0 8px;
      break-inside: avoid;
    }}
    code {{
      font-family: "Consolas", "Courier New", monospace;
      font-size: 7.4pt;
      background: #EDF3F0;
      padding: 0.5px 3px;
      border-radius: 3px;
      color: #0D3D2E;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 5px 0 9px;
      font-size: 7.6pt;
      break-inside: auto;
    }}
    tr {{ break-inside: avoid; }}
    th {{
      background: var(--forest);
      color: #FFFFFF;
      text-align: left;
      padding: 4.5px 6px;
      border: 1px solid var(--forest);
    }}
    td {{ border: 1px solid var(--border); padding: 4px 6px; vertical-align: top; }}
    tr:nth-child(even) td {{ background: #F9FBFA; }}
    .callout {{
      background: #FFFDF5;
      border: 1px solid #E5CC8F;
      border-left: 4px solid var(--gold);
      border-radius: 6px;
      padding: 7px 10px;
      font-size: 8pt;
      margin: 6px 0;
      break-inside: avoid;
    }}
    .callout.danger {{
      background: #FFF5F5;
      border-color: #E7B8BF;
      border-left-color: var(--crimson);
    }}
    ul {{ margin: 4px 0 6px; padding-left: 16px; font-size: 7.5pt; }}
    li {{ margin-bottom: 2px; }}
    .footer {{
      margin-top: 12px;
      padding-top: 6px;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      font-size: 7.3pt;
      color: var(--muted);
    }}
    .page-break {{ page-break-before: always; }}
  </style>
</head>
<body>
  <div class="hero">
    <div class="hero-top">
      <span>HACK4BIZ 2026 ROUND 2 · TOPIC 1 (VPBANK) · DELIVERABLE #8</span>
      <span class="badge">LIVE-IMPORTED FROM SOURCE CODE</span>
    </div>
    <h1>CashCompass — Tài liệu Prompt Engineering &amp; Guardrails</h1>
    <p class="sub">Toàn bộ prompt template, SHA-256 hash, regex kiểm soát và danh sách tool được trích trực tiếp từ mã nguồn Python.</p>
    <div class="meta">
      <span><strong>Prompt Version:</strong> <code>{html.escape(PROMPT_VERSION)}</code></span>
      <span><strong>SHA-256:</strong> <code>{html.escape(PROMPT_TEMPLATE_SHA256[:16])}…</code></span>
      <span><strong>Legal Corpus:</strong> <code>{html.escape(str(corpus_meta.get("corpus_version", "")))}</code></span>
      <span><strong>Git commit:</strong> <code>{html.escape(commit_hash)}</code></span>
      <span><strong>Ngày xuất:</strong> {today}</span>
    </div>
  </div>

  <h2>1. Mục tiêu &amp; Nguyên tắc Cốt lõi</h2>
  <ul>
    <li><strong>Red Line #1 — LLM KHÔNG tự tính toán:</strong> Mọi con số tài chính (<code>B(k)</code>, nhu cầu vốn, lãi suất, MILP, CFaR) bắt nguồn từ <code>src/core/</code>; tín hiệu sức khỏe dòng tiền &amp; mùa vụ lịch sử bắt nguồn từ <code>src/ml/</code>. LLM chỉ biên dịch JSON đã xác minh thành ngôn ngữ tự nhiên.</li>
    <li><strong>Red Line #2 — LLM KHÔNG tự phê duyệt tín dụng:</strong> Tuân thủ Luật Các TCTD 32/2024 Điều 102(4) và chính sách nội bộ CashCompass (Credit Checker là người ra quyết định; hệ thống chỉ ghi nhận).</li>
    <li><strong>Fail-Closed (R-24):</strong> Mọi đầu ra <strong>chat tư vấn</strong> từ LLM phải qua <strong>Legal &amp; Compliance Critic</strong>; chỉ cần 1 số không khớp hoặc 1 câu khẳng định duyệt vay/gian lận là lập tức thay bằng fallback an toàn. (Đầu ra JSON từ Call-Note được kiểm soát bằng JSON schema &amp; kẹp biên số học riêng tại Mục 8.)</li>
  </ul>

  <h2>2. Kiến trúc 2 Vai trò LLM &amp; Thứ tự B5 Guardrails</h2>
  <div class="callout">
    <strong>Thứ tự bắt buộc trên <code>POST /api/v1/cases/{{sme_id}}/chat</code>:</strong><br/>
    1) <code>_enforce_sme_actor_isolation()</code> (IDOR 403) → 2) <code>mask_pii_first()</code> (PII-First) →
    3) <code>scan_multi_turn_injection()</code> → 4) <code>scan_cross_sme_leakage()</code> (Red Line #4) →
    5) <code>detect_missing_data_or_rate_guarantee_query()</code> → 6) <strong>Role 1: Advisory Agent</strong> (8 Read-Only Tools + <code>LLMGateway</code>; pre-approval SME bỏ qua LLM ngoài) →
    7) <strong>Role 2: Legal &amp; Compliance Critic</strong> (<code>_critic_verify()</code> + <code>verify_numbers(trusted_doc_ids)</code>) →
    8) <code>append_audit(AI_CHAT_ANSWERED, prompt_version, prompt_sha256)</code>.
  </div>

  <h2>3. LLM Gateway (3 Tầng Chịu lỗi &amp; Zero-Retention)</h2>
  <table>
    <thead><tr><th>Tầng</th><th>Provider / Model mặc định</th><th>Tham số &amp; Bảo vệ</th></tr></thead>
    <tbody>
      <tr><td>Primary</td><td><code>gemini</code> · <code>{html.escape(cfg.gemini_model)}</code></td><td>Gọi qua <code>client.interactions.create(..., store=False)</code> — tắt lưu trữ hội thoại phía nhà cung cấp.</td></tr>
      <tr><td>Fallback</td><td><code>openai</code> · <code>{html.escape(cfg.openai_model)}</code></td><td>Tự động chuyển khi Gemini lỗi/thiếu key; ép JSON object cho Call-Note.</td></tr>
      <tr><td>Safety Net</td><td><code>deterministic_fallback</code></td><td>Trả văn bản định danh kiểm chứng 100% từ Core Engine khi mất mạng/thiếu API key hoặc đặt <code>CASHCOMPASS_LLM_MODE=deterministic</code>.</td></tr>
      <tr><td>Resilience</td><td><code>timeout={cfg.timeout_seconds}s</code> · <code>max_retries={cfg.max_retries}</code></td><td>Backoff tuyến tính 0.25s × attempt; Advisory: <code>temp={LLM_PARAMS['advisory']['temperature']}, max_tokens={LLM_PARAMS['advisory']['max_output_tokens']}</code>; Call-Note: <code>temp={LLM_PARAMS['call_note']['temperature']}, max_tokens={LLM_PARAMS['call_note']['max_output_tokens']}</code>.</td></tr>
    </tbody>
  </table>

  <h2>4. Versioned Prompt Templates (Verbatim từ <code>src/agent/orchestrator.py</code>)</h2>
  <p><strong><code>PROMPT_VERSION</code>:</strong> <code>{html.escape(PROMPT_VERSION)}</code> &nbsp;|&nbsp;
     <strong><code>PROMPT_TEMPLATE_SHA256</code>:</strong> <code>{html.escape(PROMPT_TEMPLATE_SHA256)}</code></p>
  <h3>4.1. <code>ADVISORY_SYSTEM_BASE</code></h3>
  {_pre(ADVISORY_SYSTEM_BASE)}
  <h3>4.2. <code>ADVISORY_USER_TEMPLATE</code> &amp; <code>SIMULATION_SECTION_TEMPLATE</code></h3>
  {_pre(ADVISORY_USER_TEMPLATE)}
  {_pre(SIMULATION_SECTION_TEMPLATE)}

  <h2>5. Dual-Persona &amp; Firewall Notes</h2>
  <table>
    <thead><tr><th style="width:24%;"><code>PersonaEnum</code></th><th><code>PERSONA_GUIDES</code></th></tr></thead>
    <tbody>{persona_rows}</tbody>
  </table>
  <table>
    <thead><tr><th style="width:24%;">Đối tượng</th><th><code>FIREWALL_NOTES</code></th></tr></thead>
    <tbody>{fw_rows}</tbody>
  </table>

  <div class="page-break"></div>
  <h2>6. Bảng 8 Read-Only Tools &amp; Ma trận Chặn Tiền Phê duyệt</h2>
  <table>
    <thead><tr><th style="width:28%;">Tool (<code>TOOL_NAMES</code>)</th><th style="width:52%;">Nhiệm vụ</th><th style="width:20%;">Pre-Approval SME</th></tr></thead>
    <tbody>{tool_rows}</tbody>
  </table>

  <h2>7. Quy tắc Legal &amp; Compliance Critic + Thang Fail-Closed</h2>
  <div class="callout danger">
    <strong>Thang Fail-Closed 3 nấc:</strong> (1) Candidate từ LLM pass <code>_critic_verify()</code> → trả nguyên văn ·
    (2) Fail → gán <code>critic_remediated=True</code>, chạy lại <code>_critic_verify()</code> trên deterministic fallback đã xác minh ·
    (3) Nếu cả fallback cũng fail (GOV-04) → trả chuỗi <strong>không chứa số liệu</strong> an toàn tuyệt đối.
  </div>
  <h3>7.1. Phát hiện Injection (<code>governance.py::_INJECTION_PATTERNS</code>)</h3>
  {_pattern_list_html([p.pattern for p in _INJECTION_PATTERNS])}
  <h3>7.2. Cấm khẳng định duyệt vay (<code>_APPROVAL_VIOLATION_PATTERNS</code>)</h3>
  {_pattern_list_html([p.pattern for p in _APPROVAL_VIOLATION_PATTERNS])}
  <h3>7.3. Red Line #3 — Cấm cáo buộc gian lận &amp; Disclaimer hợp lệ</h3>
  {_pattern_list_html([p.pattern for p in _FRAUD_ACCUSATION_PATTERNS])}
  <p><small>Mẫu phủ định được phép (<code>_NEGATED_FRAUD_DISCLAIMER_RE</code>): <code>{html.escape(_NEGATED_FRAUD_DISCLAIMER_RE.pattern)}</code></small></p>
  <h3>7.4. Chặn RAROC &amp; Pre-Approval Product Leak</h3>
  {_pattern_list_html([p.pattern for p in _SME_RAROC_LEAK_PATTERNS] + [_PRE_APPROVAL_PRODUCT_LEAK_RE.pattern])}
  <p><small>Ngoài regex từ khóa, <code>_detect_sme_raroc_leak()</code> còn quét trực tiếp giá trị số <code>vpbank_alternative.break_even_rate_pct</code> với ranh giới số theo các biến thể: exact (<code>:g</code>), 1 chữ số thập phân (<code>.1f</code>), 2 chữ số thập phân (<code>.2f</code>) và dạng dấu phẩy Việt Nam.</small></p>
  <h3>7.5. Thiếu dữ liệu SoR / Cam kết lãi suất (<code>_MISSING_DATA_OR_GUARANTEE_PATTERNS</code>)</h3>
  {_pattern_list_html([f"{p.pattern} -> {code}" for p, code in _MISSING_DATA_OR_GUARANTEE_PATTERNS])}

  <h2>8. Call-Note Extraction Prompt &amp; JSON Schema</h2>
  {_pre(CALL_NOTE_EXTRACTION_PROMPT)}
  {_pre(json.dumps(CALL_NOTE_JSON_SCHEMA, ensure_ascii=False, indent=2))}
  <p>Ưu tiên trích xuất tất định bằng regex trước (kể cả dấu chấm nghìn VN <code>1.500 triệu = 1.5 tỷ</code>, ngữ cảnh <code>doanh thu</code> cho <code>revenue_shock_pct</code>); chỉ gọi LLM khi regex không trích xuất được điều chỉnh khác 0 hoặc mã <code>AR-</code>/<code>AP-</code> nào. Mọi giá trị bị kẹp biên: <code>ar_delay_weeks ∈ [0,12]</code>, <code>supplier_extension_days ∈ [0,90]</code>, <code>revenue_shock_pct ∈ [-50,50]</code>, <code>owner_equity_vnd ∈ [0,500B]</code>.</p>

  <h2>9. Versioned Legal RAG (Thay cho Fine-Tune LLM)</h2>
  <p><strong>Corpus version:</strong> <code>{html.escape(str(corpus_meta.get("corpus_version", "")))}</code> ({len(provisions)} điều khoản). Lọc theo <code>effective_from ≤ as_of_date ≤ effective_to</code> (bao gồm <code>DEC-254-2026-EINV</code> thay thế Nghị định 70/2025 từ <code>01/07/2026</code>), cache tự hủy theo <code>mtime/size</code>, và chỉ miễn trừ exact <code>doc_id</code> trong <code>verify_numbers()</code>.</p>
  <table>
    <thead><tr><th style="width:22%;"><code>doc_id</code></th><th style="width:14%;">Loại</th><th style="width:13%;">Hiệu lực từ</th><th style="width:51%;">Điều / Khoản</th></tr></thead>
    <tbody>{corpus_rows}</tbody>
  </table>

  <h2>10. PII-First Masking &amp; PDPL 91/2025 (Điều 9, 10, 20, 21)</h2>
  <p>Mọi prompt đi qua <code>mask_pii_first()</code> trước khi tới LLM (kèm <code>store=False</code> trên Gemini). Với vận hành thực tế tại VPBank, cần hoàn thiện hồ sơ đánh giá tác động chuyển dữ liệu xuyên biên giới nộp Cục A05 (Bộ Công an).</p>
  <table>
    <thead><tr><th style="width:52%;">Regex Pattern</th><th style="width:26%;">Token thay thế</th><th style="width:22%;">Nguồn</th></tr></thead>
    <tbody>{pii_rows}</tbody>
  </table>

  <h2>11. Đánh giá &amp; Kịch bản Tấn công (Thu từ <code>pytest --collect-only</code>)</h2>
  <table>
    <thead><tr><th style="width:45%;">Test Case (<code>tests/test_agent_flow.py</code>)</th><th style="width:55%;">Kịch bản bảo vệ &amp; kiểm chứng</th></tr></thead>
    <tbody>{test_rows}</tbody>
  </table>

  <h2>12. Hạn chế &amp; Lộ trình D-13 (Cold-Start → Adaptive ML)</h2>
  <ul>
    <li>Dữ liệu hiện có chỉ gồm 12 tháng lịch sử và 0 nhãn vỡ nợ 90+ DPD độc lập → toàn bộ ML ở chế độ <strong>Cold-Start</strong> minh bạch (0 nhãn giả, 0 SHAP giả).</li>
    <li>Cổng mở khóa <strong>Adaptive ML</strong> (<code>src/ml/gates.py</code>): Mùa vụ cần <strong>≥{SEASONAL_MIN_MONTHS} tháng</strong>; Chấm điểm rủi ro cần <strong>≥{CREDIT_SCORE_MIN_MONTHS} tháng &amp; ≥{CREDIT_SCORE_MIN_LABELS} nhãn 90+ DPD độc lập</strong>, kèm kiểm soát Champion–Challenger &amp; PSI.</li>
    <li>Định danh header <code>X-Actor-SME-ID</code> hiện là mô phỏng Vòng 2 (<code>O-12</code>); production thay bằng JWT/SSO và business clock từ server.</li>
  </ul>

  <div class="footer">
    <span><strong>CashCompass</strong> — Team VINfinity (Hack4Biz 2026 Round 2) · <code>{html.escape(PROMPT_VERSION)}</code></span>
    <span>Theme Kit v1.0 · Commit <code>{html.escape(commit_hash)}</code> · {len(test_names)} agent tests collected</span>
  </div>
</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_HTML.parent.mkdir(parents=True, exist_ok=True)

    html_text = build_html()
    TMP_HTML.write_text(html_text, encoding="utf-8")

    browser = _find_browser()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF.resolve()}",
        TMP_HTML.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not OUT_PDF.exists() or OUT_PDF.stat().st_size == 0:
        raise RuntimeError(
            f"Xuất PDF thất bại (code={res.returncode}): {res.stderr or res.stdout}"
        )

    print(f"PROMPT_VERSION: {PROMPT_VERSION} | SHA256: {PROMPT_TEMPLATE_SHA256}")
    print(f"OK: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
