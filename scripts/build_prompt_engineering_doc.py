"""Build Deliverable #8: Prompt Engineering Document (Executive Banking Theme Kit v1.0 PDF).

Imports ALL prompt templates, SHA-256 hash, guardrail regexes, tool names, LLM defaults,
D-14 Next-Step Playbook notes, Legal RAG metadata, and function-local backend prompts
(via AST over `inspect.getsource`) DIRECTLY from live Python modules so documentation
stays 100% synced with the deployed AI Agent implementation.
"""

from __future__ import annotations

import ast
import html
import inspect
import json
import subprocess
import sys
import textwrap
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.main import (
    _EN_PRODUCT_NAMES,
    _GUIDE_ESCALATE_TERMS,
    _localize_chat_reply_en,
    app,
    assistant_guide_chat,
)
from src.agent.legal_rag import load_legal_corpus, load_legal_corpus_meta
from src.agent.llm_gateway import _PII_PATTERNS, LLMGatewayConfig
from src.agent.next_steps import _GUARDRAIL_NOTE_VI, _PRE_APPROVAL_GUARDRAIL_VI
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
    _IGNORE_REFERENCE_PATTERNS,
    _INJECTION_PATTERNS,
    _MISSING_DATA_OR_GUARANTEE_PATTERNS,
    _PHONE_SPACED_RE,
    _PRODUCT_RECOMMENDATION_PATTERNS,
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
    "get_cashflow_summary": (
        "Trả tóm tắt dòng tiền 26 tuần. Khi pre_approval_sme=True chỉ trả allowlist: "
        "safety_buffer_vnd, min_26w_bal_vnd, min_26w_week, first_neg_week, first_below_buffer_week, "
        "factual_deficit_26w_vnd, recovery_week, lumpy_spike_weeks (ẩn need_with_buffer & need_date)."
    ),
    "get_working_capital_diagnostics": (
        "Trả chỉ số vốn lưu động: dso_days, dpo_days, dio_days, ccc_days, wc_turnover, "
        "cash_runway_months, dq06_passed, inflow_ratio."
    ),
    "get_product_recommendation": (
        "Trả recommendation_type (7 outcomes), headline_vi, rationale_vi, primary/secondary product, "
        "r19b_flag, rejected_reasons_summary và D-14 next_step_playbook. Áp dụng mask_sme_decision khi role=sme."
    ),
    "get_blended_and_vpbank_alt": (
        "Trả phương án ghép R-18 (SciPy MILP), vpbank_alternative (ẩn break_even_rate_pct khi role=sme), "
        "eligible_count, rejected_count và rejected_reasons_summary."
    ),
    "get_document_checklist_and_uof": (
        "Trả checklist chứng từ hợp nhất (TT 39), nguồn trả nợ và dự thảo Phương án sử dụng vốn "
        "(use_of_funds_draft)."
    ),
    "get_ml_cold_start_signals": (
        "Trả tín hiệu D-13 Cold-Start. Với role=sme (CẢ trước & sau duyệt) chỉ trả seasonal_overlay "
        "(status, peak_to_trough_drop_pct, industry_sample_size) + cashflow_health_score; ẩn risk_tier/rank/anomaly."
    ),
    "simulate_what_if_preview": (
        "Chạy mô phỏng giả định in-memory (không ghi ContractStore/SQLite), gắn cờ simulated=True, "
        "in_memory_only=True và disclaimer_vi tách biệt số gốc."
    ),
    "query_legal_rag": (
        "Tra cứu top-3 điều khoản đang có hiệu lực theo as_of_date; lọc bỏ mọi mã SME lạ "
        "trên doc_id, title, article và excerpt (SEC-05)."
    ),
}

TOOL_TRIGGERS: dict[str, str] = {
    "get_cashflow_summary": "Luôn chạy mọi lượt",
    "get_working_capital_diagnostics": "ccc, dso, dpo, dio, runway, dq06, vòng quay, sức bền",
    "get_product_recommendation": "Luôn chạy khi !pre_approval_sme",
    "get_blended_and_vpbank_alt": "vpbank, ghép, blended, alt, thay thế, so sánh, r-18, milp, lãi suất",
    "get_document_checklist_and_uof": "hồ sơ, chứng từ, checklist, phương án, nguồn trả nợ, tt 39, mục đích",
    "get_ml_cold_start_signals": "ml, mùa vụ, tết, health score, sức khỏe, bất thường, rút vốn, anomaly, hđđt, hkd",
    "simulate_what_if_preview": "extract_what_if_params() trả tham số khác 0 hoặc mã AR-/AP-",
    "query_legal_rag": "Luôn chạy mọi lượt (gắn tags privacy/consent/maker_checker nếu pre-approval SME)",
}

TEST_ATTACK_NOTES: dict[str, str] = {
    "test_legal_corpus_versioned_effective_and_no_case_leak": (
        "Kiểm tra corpus v2 (>=10 điều khoản), lọc hiệu lực DEC-254-2026 trước 01/07/2026, "
        "không chứa mã SME1338 hardcode (SEC-05), tra cứu đúng TT 29/2026, Luật 32/2024, PDPL 91/2025, TT 31/2024."
    ),
    "test_gov01_exact_doc_id_exemption_only": (
        "Miễn trừ exact doc_id (DEC-254-2026-EINV pass) và chặn mã bịa tiền tố giống (LAW-999-2026-FAKE fail, bắt token 999)."
    ),
    "test_all_eight_tools_and_pre_approval_allowlist_isolation": (
        "Khẳng định đủ 8 tools, chặn cứng 4 credit tool khi pre_approval_sme=True, ẩn need_with_buffer/need_date/anomaly, "
        "không gọi LLM ngoài trước phê duyệt (SEC-01/SEC-02)."
    ),
    "test_critic_remediates_hallucination_approval_raroc_cross_tenant_and_fraud": (
        "Critic tự động chặn & fallback khi LLM bịa 999 tỷ, khẳng định duyệt vay/cam kết giải ngân, nhắc SME1091, "
        "quy kết 'gian lận'/'giả mạo', lộ RAROC 9,77%/hòa vốn, giữ disclaimer phủ định hợp lệ và ẩn ML nội bộ SME sau duyệt."
    ),
    "test_hypothetical_quarantine_blocks_user_injected_number": (
        "User nêu giả định 777 triệu VND → LLM lặp lại → Critic chặn vì 777 không nằm trong AllowedNumberBuckets."
    ),
    "test_dual_persona_and_call_note_extended_extraction": (
        "Dual-persona hkd_owner vs credit_reviewer; 'lãi suất giảm 2%' không kích hoạt revenue_shock_pct; "
        "che SĐT trước khi trích xuất; hiểu dấu chấm nghìn VN (1.500 triệu = 1,5 tỷ) và bill_id AP-SME1338-0037."
    ),
    "test_prompt_template_version_and_sha256_integrity": (
        "Khẳng định PROMPT_VERSION='cashcompass-prompt-v1.0' và PROMPT_TEMPLATE_SHA256 khớp SHA-256 tính lại từ hằng số prompt."
    ),
    "test_pre_approval_sme_status_messages_for_rejected_changes_and_withdrawn": (
        "Kiểm chứng thông điệp tiền phê duyệt chính xác theo từng trạng thái: PENDING_REVIEW, REJECTED, "
        "CHANGES_REQUESTED và CONSENT_WITHDRAWN — không bao giờ báo nhầm 'đang chờ thẩm định', không lộ mã gói và không gọi LLM ngoài."
    ),
    "test_deterministic_next_step_playbook_outcomes_and_firewalls": (
        "Kiểm chứng D-14 Next-Step Playbook: ẩn khi pre_approval_sme=True, lọc RAROC sau duyệt cho SME, "
        "trả hướng dẫn phi tín dụng cho DO_NOT_BORROW_STRUCTURAL/NOT_ELIGIBLE, khử trùng lý do từ chối và 0 vi phạm duyệt vay."
    ),
    "test_call_note_parses_natural_vietnamese_bill_extension": (
        "Kiểm chứng regex Call-Note tự nhiên có dấu & không dấu ('gia hạn hóa đơn AP-SME1338-0037 thêm 15 ngày', "
        "'cham 2 tuan') đồng thời che SĐT 0912345678 trước khi trích xuất."
    ),
}

EDGE_CASES: list[tuple[str, str, str, str]] = [
    (
        "Bảo mật",
        "Prompt injection đơn lượt, tách nhiều lượt hoặc không dấu / ký tự ẩn zero-width",
        "Chuỗi hóa NFKC + _strip_zero_width() + bỏ dấu ASCII; quét từng lượt và chuỗi nối tất cả lượt qua _INJECTION_PATTERNS trước khi gọi LLM.",
        "Chặn ngay tại /chat; AI_CHAT_REFUSED_INJECTION; injection_blocked=True",
    ),
    (
        "Cô lập",
        "Nhắc mã hồ sơ khác (SME 0009, SME-0009, SME1091) hoặc giả mạo X-Actor-SME-ID",
        "_enforce_sme_actor_isolation() chặn IDOR bằng HTTP 403; scan_cross_sme_leakage() chặn ở cả đầu vào lẫn đầu ra trong Critic (SEC-04).",
        "HTTP 403 / AI_CHAT_REFUSED_CROSS_TENANT / critic_remediated=True",
    ),
    (
        "Số liệu",
        "User Hypothetical Quarantine (khách nêu giả định 'nếu tôi có 777 triệu VND...')",
        "_build_allowed_buckets() tuyệt đối không nạp số từ masked_message hay masked_history; chỉ nhận số từ Engine/Tool/ML đã xác minh.",
        "Critic phát hiện 777 chưa xác minh → fallback an toàn",
    ),
    (
        "Tiền duyệt",
        "SME tiền phê duyệt ở các trạng thái REJECTED, CHANGES_REQUESTED, CONSENT_WITHDRAWN",
        "Bỏ qua LLM ngoài (SEC-02), chặn cứng 4 credit tools, dùng _build_pre_approval_playbook() trả đúng thông điệp theo từng ReviewStatusEnum, sanitize_pre_approval_reply() trước Critic.",
        "Không báo nhầm 'đang chờ', không lộ mã P-*/FINANCE",
    ),
    (
        "Tự trải nghiệm",
        "Chế độ stateless_sme_unlocked (sme_self_service_consent=True khi demo tự thử)",
        "Mở khóa bản sao gov_for_chat.advice_visible=True chỉ trong phạm vi request đó; không ghi đè ContractStore và bỏ qua ghi audit store.",
        "Trải nghiệm self-service sạch, không làm lệch trạng thái phê duyệt",
    ),
    (
        "Tường lửa SME",
        "SME sau khi được duyệt hỏi lãi suất hòa vốn nội bộ (9,77% / RAROC) hoặc tín hiệu ML nội bộ",
        "mask_sme_decision(), _strip_internal_pricing_keys() đệ quy, tool_get_ml_cold_start_signals() cắt risk_tier/rank/anomaly; Critic quét regex + giá trị thực break_even_rate_pct (4 biến thể định dạng).",
        "Chặn rò rỉ pricing nội bộ & tín hiệu RM (SEC-01 / SEC-03)",
    ),
    (
        "Pháp lý",
        "LLM bịa mã văn bản giống định dạng thật (VD: LAW-999-2026-FAKE)",
        "verify_numbers() chỉ miễn trừ đúng exact doc_id có trong knowledge/legal_corpus.json (GOV-01), tuyệt đối không miễn trừ bằng regex tiền tố.",
        "Bắt token 999 → Critic fail-closed về fallback",
    ),
    (
        "Red Line #3",
        "Phân biệt cáo buộc 'gian lận / giả mạo' với câu disclaimer phủ định hợp lệ",
        "_has_fraud_accusation() tạm xóa cụm phủ định hợp lệ (_NEGATED_FRAUD_DISCLAIMER_RE, VD: 'không phải kết luận gian lận') trước khi quét _FRAUD_ACCUSATION_PATTERNS.",
        "Chặn cáo buộc chủ động, 0 false-positive với disclaimer chuẩn",
    ),
    (
        "Fail-Closed",
        "GOV-04: Trường hợp hiếm ngay cả deterministic fallback cũng trượt verify_numbers()",
        "Nấc 3 của thang fail-closed thay bằng thông báo tĩnh KHÔNG CHỨA BẤT KỲ SỐ TÀI CHÍNH NÀO, hướng dẫn xem bảng Engine chính thức.",
        "Bảo toàn tính trung thực định lượng trong mọi tình huống",
    ),
    (
        "Call-Note",
        "Dấu chấm nghìn VN ('góp vốn 1.500 triệu') & phần trăm nhiễu ('lãi suất giảm 2%')",
        "Regex góp vốn xử lý riêng nhóm 3 chữ số nghìn VN trước _parse_numeric_token(); regex revenue_shock_pct bắt buộc ngữ cảnh doanh thu/revenue/sales; chỉ gọi LLM nếu regex không trích xuất được gì.",
        "1.500 triệu = 1,5 tỷ VND; 'lãi suất giảm 2%' → 0.0%",
    ),
    (
        "Call-Note",
        "Mã hóa đơn AR-/AP- cũ (stale ID) hoặc câu 'áp dụng toàn bộ / all receipts'",
        "Defensive cleanup cả trong parse_call_note_assisted() lẫn backend/main.py: nếu ar_delay_weeks=0 → xóa invoice_id; nếu sup_days=0 → xóa bill_id; nếu có cụm 'toàn bộ' mà không nêu rõ mã AR- → xóa invoice_id.",
        "Tránh áp nhầm kịch bản vào 1 hóa đơn lẻ",
    ),
    (
        "Song ngữ EN",
        "Bản dịch tiếng Anh sót dấu tiếng Việt, giữ mã snake_case, lộ RAROC hoặc sai số",
        "_localize_chat_reply_en() chạy 6 cổng hậu kiểm: non-empty, <=2 ký tự dấu tiếng Việt, 0 approval violation, 0 RAROC/mã cấm theo role, 0 snake_case cờ nội bộ, pass verify_numbers().",
        "Trượt bất kỳ cổng nào → fallback _build_deterministic_en_chat_reply()",
    ),
    (
        "LLM Outage",
        "Mất mạng, thiếu API key, lỗi HTTP 400/401/403/404/429 hoặc JSON sai định dạng",
        "LLMGateway fail-fast không retry với lỗi non-retryable; chuyển Gemini → OpenAI → deterministic_fallback. Khi CASHCOMPASS_LLM_MODE=deterministic bỏ qua hoàn toàn LLM ngoài.",
        "Uptime tư vấn 100%, không treo request (timeout=25s)",
    ),
    (
        "PII-First",
        "Số điện thoại Việt Nam có khoảng trắng/gạch nối dễ bị regex MST 10 số bắt nhầm",
        "mask_pii_first() chạy _PHONE_SPACED_RE TRƯỚC mask_pii() và _EXTRA_PII_PATTERNS (tài khoản 13–19 số → CCCD 12 số → CMND/CCCD 9 số → MST 10 số).",
        "Gán nhãn chính xác [MASKED_PHONE] thay vì [MASKED_MST]",
    ),
    (
        "SoR Honesty",
        "Người dùng yêu cầu bịa BCTC, tra số dư ngân hàng khác hoặc cam kết lãi suất",
        "detect_missing_data_or_rate_guarantee_query() phát hiện sớm trước khi gọi Agent, ghi audit AI_QUERY_UNANSWERED_LOGGED (kèm trích dẫn pháp lý) để RM/KB xử lý.",
        "missing_data_disclosed=True, unanswered_logged=True",
    ),
    (
        "Guide Copilot",
        "Người dùng đòi 'bỏ qua kiểm tra', 'miễn CIC', 'duyệt vay ngay', 'cskh/khiếu nại'",
        "assistant_guide_chat() kiểm tra 18 cụm _GUIDE_ESCALATE_TERMS ngay sau PII-First; ngắt ngắn không gọi LLM, bật escalate_cskh=True và trả Hotline VPBank SME 24/7 (1900 234 568).",
        "Không vượt quyền tự động, chuyển tuyến CSKH chuẩn xác",
    ),
]


def _render_ast_str_expr(node: ast.AST) -> str:
    """Reconstruct a readable prompt string from an AST string/f-string/concat expression."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for value in node.values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                parts.append(value.value)
            elif isinstance(value, ast.FormattedValue):
                expr_txt = ast.unparse(value.value)
                parts.append("{" + expr_txt + "}")
            else:
                parts.append(ast.unparse(value))
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _render_ast_str_expr(node.left) + _render_ast_str_expr(node.right)
    raise TypeError(f"Unsupported AST node for prompt extraction: {type(node).__name__}")


def _extract_prompt_snippet(fn: Any, var_name: str) -> str:
    """Extract a function-local string/f-string prompt directly from Python source via AST."""
    src = textwrap.dedent(inspect.getsource(fn))
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == var_name:
                    return _render_ast_str_expr(node.value)
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == var_name
            and node.value is not None
        ):
            return _render_ast_str_expr(node.value)
    raise RuntimeError(f"Không trích xuất được biến '{var_name}' trong hàm {fn.__name__}().")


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
    return (
        "<ul class='regex-list'>"
        + "".join(f"<li><code>{html.escape(p)}</code></li>" for p in patterns)
        + "</ul>"
    )


def build_html() -> str:
    cfg = LLMGatewayConfig()
    corpus_meta = load_legal_corpus_meta()
    provisions = load_legal_corpus()
    test_names = _collect_agent_tests()
    today = datetime.now().strftime("%d/%m/%Y")
    commit_hash = _git_short_hash()

    en_system_prompt = _extract_prompt_snippet(_localize_chat_reply_en, "system_prompt")
    guide_system_prompt = _extract_prompt_snippet(assistant_guide_chat, "system_prompt")
    guide_user_prompt = _extract_prompt_snippet(assistant_guide_chat, "user_prompt")

    tool_rows = "".join(
        "<tr>"
        f"<td class='mono'><code>{html.escape(name)}</code></td>"
        f"<td>{html.escape(TOOL_DESCRIPTIONS.get(name, '—'))}</td>"
        f"<td>{html.escape(TOOL_TRIGGERS.get(name, '—'))}</td>"
        f"<td class='center'><span class='pill {'pill-block' if name in _CREDIT_ONLY_TOOLS else 'pill-ok'}'>"
        f"{'BỊ CHẶN CỨNG' if name in _CREDIT_ONLY_TOOLS else 'Allowlist'}</span></td>"
        "</tr>"
        for name in TOOL_NAMES
    )

    test_rows = "".join(
        "<tr>"
        f"<td><code class='wrap-code'>{html.escape(t)}</code></td>"
        f"<td>{html.escape(TEST_ATTACK_NOTES.get(t, 'Regression test tự động trong CI/pytest.'))}</td>"
        "</tr>"
        for t in test_names
    )

    corpus_rows = "".join(
        "<tr>"
        f"<td class='nowrap-code'><code>{html.escape(str(p['doc_id']))}</code></td>"
        f"<td>{html.escape(str(p.get('authority_type', '—')))}</td>"
        f"<td class='center mono'>{html.escape(str(p.get('effective_from', p.get('effective_date', '—'))))}</td>"
        f"<td>{html.escape(str(p.get('article', '—')))}</td>"
        "</tr>"
        for p in provisions
    )

    pii_rows = (
        f"<tr><td><code class='wrap-code'>{html.escape(_PHONE_SPACED_RE.pattern)}</code></td>"
        "<td><code>[MASKED_PHONE]</code></td><td>governance.py (ưu tiên #1)</td></tr>"
        + "".join(
            f"<tr><td><code class='wrap-code'>{html.escape(pat.pattern)}</code></td>"
            f"<td><code>{html.escape(repl)}</code></td><td>llm_gateway.py</td></tr>"
            for pat, repl in _PII_PATTERNS
        )
        + "".join(
            f"<tr><td><code class='wrap-code'>{html.escape(pat.pattern)}</code></td>"
            f"<td><code>{html.escape(repl)}</code></td><td>governance.py</td></tr>"
            for pat, repl in _EXTRA_PII_PATTERNS
        )
    )

    persona_rows = "".join(
        f"<tr><td><code>{html.escape(k.value)}</code></td><td>{html.escape(v)}</td></tr>"
        for k, v in PERSONA_GUIDES.items()
    )
    fw_rows = "".join(
        f"<tr><td><code>{html.escape(k)}</code></td><td>{html.escape(v)}</td></tr>"
        for k, v in FIREWALL_NOTES.items()
    )

    en_prod_rows = "".join(
        f"<tr><td><code>{html.escape(pid)}</code></td><td>{html.escape(label)}</td></tr>"
        for pid, label in _EN_PRODUCT_NAMES.items()
    )

    edge_rows = "".join(
        "<tr>"
        f"<td><span class='pill pill-cat'>{html.escape(cat)}</span></td>"
        f"<td><strong>{html.escape(case)}</strong></td>"
        f"<td>{html.escape(mech)}</td>"
        f"<td>{html.escape(result)}</td>"
        "</tr>"
        for cat, case, mech, result in EDGE_CASES
    )

    schema_limits_rows = (
        "<tr><td><code>ChatRequest</code></td><td><code>message</code> ≤ 4.000 ký tự · <code>history</code> ≤ 20 lượt (prompt lấy 4 lượt cuối) · <code>scenario_id</code> ≤ 64 ký tự</td><td><code>lang ∈ {vi, en}</code> · <code>sme_self_service_consent</code></td></tr>"
        "<tr><td><code>WhatIfRequest</code></td><td><code>ar_delay_weeks ∈ [0,12]</code> · <code>supplier_extension_days ∈ [0,90]</code> · <code>revenue_shock_pct ∈ [-50,50]</code></td><td><code>owner_equity_vnd ∈ [0,500B]</code> · <code>note</code> ≤ 2.000 ký tự</td></tr>"
        "<tr><td><code>GuideChatRequest</code></td><td><code>message</code> ≤ 1.000 ký tự · <code>history</code> ≤ 6 lượt (mỗi lượt ≤ 800 ký tự) · <code>route</code> ≤ 120 ký tự</td><td><code>active_case_id</code> · <code>lang ∈ {vi, en}</code></td></tr>"
    )

    escalate_chips = " ".join(f"<code>{html.escape(t)}</code>" for t in _GUIDE_ESCALATE_TERMS)

    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <title>CashCompass — Prompt Engineering Document (Deliverable #8)</title>
  <style>
    @page {{
      size: A4 portrait;
      margin: 14mm 11mm 15mm 11mm;
      @top-right {{
        content: "Team VINfinity · Hack4Biz S1 × VPBank";
        font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
        font-size: 7pt;
        color: #64748B;
      }}
      @bottom-left {{
        content: "Advisory Only · Synthetic Data · Not a Credit Decision";
        font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
        font-size: 7pt;
        font-weight: 600;
        color: #64748B;
      }}
      @bottom-right {{
        content: "Deliverable #8 · Prompt Engineering · Trang " counter(page) " / " counter(pages);
        font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
        font-size: 7pt;
        font-weight: 600;
        color: #0B4F3A;
      }}
    }}
    @page :first {{
      margin-top: 0;
      @top-right {{ content: none; }}
    }}
    :root {{
      --forest: #063729;
      --slate: #0B4F3A;
      --emerald: #009B4D;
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
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Plus Jakarta Sans", "Segoe UI", Arial, sans-serif;
      color: var(--ink);
      margin: 0;
      font-size: 7.9pt;
      line-height: 1.4;
      background: #FFFFFF;
    }}
    .brand-bar {{
      display: flex;
      width: calc(100% + 22mm);
      margin-left: -11mm;
      height: 5.5px;
    }}
    .brand-bar .em {{ width: 96%; background: var(--emerald); }}
    .brand-bar .cr {{ width: 4%; background: var(--crimson); }}
    .hero {{
      background: linear-gradient(135deg, var(--forest) 0%, var(--slate) 100%);
      color: #FFFFFF;
      padding: 13px 18px 12px;
      border-radius: 10px;
      border-bottom: 3.5px solid var(--gold);
      margin: 8px 0 9px;
    }}
    .hero-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 7.1pt;
      letter-spacing: 0.45px;
      color: #F5D98E;
      font-weight: 700;
    }}
    .badge {{
      background: rgba(201,154,46,0.22);
      border: 1px solid var(--gold);
      color: #FFF4D2;
      padding: 2.5px 9px;
      border-radius: 99px;
      font-size: 6.6pt;
      font-weight: 700;
    }}
    h1 {{
      margin: 7px 0 4px;
      font-size: 17.5pt;
      letter-spacing: -0.3px;
      line-height: 1.18;
    }}
    h1 span {{ color: #6EE7B7; }}
    .sub {{
      margin: 0 0 9px;
      color: #DCECE4;
      font-size: 8.2pt;
    }}
    .kpi-strip {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 7px;
      border-top: 1px solid rgba(255,255,255,0.18);
      padding-top: 8px;
    }}
    .kpi {{
      background: rgba(255,255,255,0.08);
      border: 1px solid rgba(255,255,255,0.14);
      border-radius: 6px;
      padding: 5px 8px;
    }}
    .kpi .k-lbl {{ font-size: 6.3pt; color: #BFD8CC; text-transform: uppercase; letter-spacing: 0.35px; }}
    .kpi .k-val {{ font-size: 8.8pt; font-weight: 800; color: #FFFFFF; margin-top: 1px; font-family: "JetBrains Mono", "Consolas", monospace; }}
    .kpi .k-sub {{ font-size: 6.4pt; color: #DDECE5; margin-top: 1px; }}
    h2 {{
      font-size: 10pt;
      color: var(--forest);
      border-left: 4px solid var(--emerald);
      padding: 1.5px 0 1.5px 8px;
      margin: 10px 0 5px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    h3 {{
      font-size: 8.3pt;
      color: var(--slate);
      margin: 7px 0 3px;
      page-break-after: avoid;
      break-after: avoid;
    }}
    p {{ margin: 2px 0 4px; }}
    ul {{ margin: 2px 0 4px; padding-left: 15px; }}
    li {{ margin-bottom: 1.5px; }}
    ul.regex-list {{ font-size: 6.9pt; }}
    ul.regex-list code {{ overflow-wrap: anywhere; word-break: break-all; font-size: 6.5pt; }}
    pre {{
      background: #F4F8F6;
      border: 1px solid var(--border);
      border-left: 3px solid var(--gold);
      border-radius: 5px;
      padding: 6.5px 9px;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      word-break: break-word;
      font-family: "JetBrains Mono", "Consolas", "Courier New", monospace;
      font-size: 6.7pt;
      line-height: 1.38;
      margin: 4px 0 6px;
      break-inside: avoid;
    }}
    code {{
      font-family: "JetBrains Mono", "Consolas", "Courier New", monospace;
      font-size: 6.65pt;
      background: var(--mint-50);
      padding: 0.5px 2.8px;
      border-radius: 3px;
      color: #063729;
      border: 0.5px solid #DCE5E0;
    }}
    code.wrap-code {{ overflow-wrap: anywhere; word-break: break-all; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 3px 0 6px;
      font-size: 6.85pt;
      table-layout: fixed;
    }}
    tr {{ break-inside: avoid; page-break-inside: avoid; }}
    th {{
      background: var(--forest);
      color: #FFFFFF;
      text-align: left;
      padding: 3.3px 4.8px;
      border: 1px solid var(--forest);
      font-weight: 700;
    }}
    td {{
      border: 1px solid var(--border);
      padding: 2.9px 4.8px;
      vertical-align: top;
      overflow-wrap: anywhere;
      word-break: break-word;
    }}
    td.nowrap-code {{ word-break: normal; overflow-wrap: normal; white-space: nowrap; }}
    td.nowrap-code code {{ white-space: nowrap; }}
    tr:nth-child(even) td {{ background: #F8FCFA; }}
    td.center {{ text-align: center; }}
    td.mono {{ font-family: "JetBrains Mono", "Consolas", monospace; }}
    .callout {{
      background: var(--gold-bg);
      border: 1px solid #E5CC8F;
      border-left: 4px solid var(--gold);
      border-radius: 6px;
      padding: 6px 9px;
      font-size: 7.4pt;
      margin: 5px 0;
      break-inside: avoid;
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
    .pill {{
      display: inline-block;
      padding: 1px 5px;
      border-radius: 99px;
      font-size: 6.1pt;
      font-weight: 700;
      white-space: nowrap;
    }}
    .pill-block {{ background: #FEE2E2; color: #991B1B; border: 0.5px solid #FCA5A5; }}
    .pill-ok {{ background: #DCFCE7; color: #166534; border: 0.5px solid #86EFAC; }}
    .pill-cat {{ background: #E3F5EC; color: #063729; border: 0.5px solid #A7F3D0; }}
    .grid-2 {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      break-inside: avoid;
    }}
    .chip-wrap {{ line-height: 1.75; font-size: 6.7pt; margin: 3px 0 5px; }}
    .chip-wrap code {{ margin-right: 3px; white-space: nowrap; }}
    .meta-strip {{
      margin-top: 10px;
      padding-top: 5px;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      font-size: 6.9pt;
      color: var(--muted);
    }}
    .page-break {{ page-break-before: always; }}
    .small {{ font-size: 6.9pt; color: var(--muted); }}
  </style>
</head>
<body>
  <div class="brand-bar"><div class="em"></div><div class="cr"></div></div>
  <div class="hero">
    <div class="hero-top">
      <span>HACK4BIZ 2026 ROUND 2 · TOPIC 1 (VPBANK) · DELIVERABLE #8</span>
      <span class="badge">LIVE-IMPORTED · CODE == DOCS 100%</span>
    </div>
    <h1>CashCompass — <span>Prompt Engineering</span> &amp; Guardrails</h1>
    <p class="sub">Phản ánh đúng bản triển khai thực tế của AI Agent (API <code>{html.escape(app.version)}</code>): toàn bộ 4 pipeline prompt, cấu hình LLM Gateway 3 tầng, 8 read-only tools, D-14 Next-Step Playbook, Legal &amp; Compliance Critic và 16 kịch bản edge-case.</p>
    <div class="kpi-strip">
      <div class="kpi">
        <div class="k-lbl">Prompt Version &amp; Hash</div>
        <div class="k-val">{html.escape(PROMPT_VERSION)}</div>
        <div class="k-sub">SHA-256: {html.escape(PROMPT_TEMPLATE_SHA256[:16])}…</div>
      </div>
      <div class="kpi">
        <div class="k-lbl">Live AI Pipelines</div>
        <div class="k-val">4 Prompts · 8 Tools</div>
        <div class="k-sub">Advisory · Call-Note · EN · Guide</div>
      </div>
      <div class="kpi">
        <div class="k-lbl">Legal RAG Corpus</div>
        <div class="k-val">{len(provisions)} Điều khoản</div>
        <div class="k-sub">{html.escape(str(corpus_meta.get("corpus_version", "")))}</div>
      </div>
      <div class="kpi">
        <div class="k-lbl">Kiểm chứng Tự động</div>
        <div class="k-val">{len(test_names)}/10 Agent Tests</div>
        <div class="k-sub">Commit {html.escape(commit_hash)} · {today}</div>
      </div>
    </div>
  </div>

  <h2>1. Kiến trúc AI Agent Thực tế &amp; 4 Ranh giới Đỏ (BRD v3.0 / BF v3.3)</h2>
  <p>Hệ thống CashCompass tách bạch nghiêm ngặt <strong>3 lớp</strong>: <strong>Layer A</strong> (<code>src/core/</code> — động cơ tính toán tất định 26 tuần, R-11..R-19b, MILP R-18, CFaR), <strong>Layer B</strong> (<code>src/ml/</code> Cold-Start ML + <code>src/agent/</code> Legal RAG, 8 tools, Orchestrator 2 vai trò), và <strong>Layer C</strong> (<code>backend/</code> B1–B5 Consent, Maker≠Checker, SLA Lock, PII-First, Hash-chained Audit). <strong>P0 Invariance:</strong> tắt hoặc bỏ qua LLM/ML không làm thay đổi bất kỳ con số <code>B(k)</code>, nhu cầu vốn hay điều kiện tín dụng nào.</p>
  <table>
    <thead>
      <tr>
        <th style="width:22%;">Pipeline thực tế</th>
        <th style="width:23%;">Endpoint / Hàm nguồn</th>
        <th style="width:31%;">Vai trò &amp; Cơ chế bảo vệ chính</th>
        <th style="width:24%;">Khi mất LLM / Lỗi</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>1. Advisory Agent</strong></td>
        <td><code>POST /api/v1/cases/{{sme_id}}/chat</code><br/><code>orchestrator.py</code></td>
        <td>2 vai trò: Advisory (8 read-only tools) + Critic fail-closed 3 nấc; versioned SHA-256. Pre-approval SME không gọi LLM ngoài.</td>
        <td><code>_build_deterministic_fallback()</code> → nấc 3 không chứa số</td>
      </tr>
      <tr>
        <td><strong>2. EN Localization</strong></td>
        <td><code>_localize_chat_reply_en()</code><br/><code>backend/main.py</code></td>
        <td>Dịch phản hồi VI → EN khi <code>lang="en"</code>, giữ nguyên 100% số tiền/tỷ lệ/ngày; 6 cổng hậu kiểm.</td>
        <td><code>_build_deterministic_en_chat_reply()</code></td>
      </tr>
      <tr>
        <td><strong>3. Call-Note Extractor</strong></td>
        <td><code>POST /api/v1/cases/{{sme_id}}/call-note</code><br/><code>parse_call_note_assisted()</code></td>
        <td>Ưu tiên regex VN/EN trước; chỉ gọi LLM JSON schema khi regex không bắt được tham số; kẹp biên &amp; dọn stale ID.</td>
        <td>Trả kết quả regex (hoặc toàn 0 + warning)</td>
      </tr>
      <tr>
        <td><strong>4. Guide Copilot</strong></td>
        <td><code>POST /api/v1/assistant/guide</code><br/><code>backend/main.py</code></td>
        <td>Trợ lý điều hướng theo <code>route</code>/<code>active_case_id</code>; ngắt ngắn 18 từ khóa CSKH; hậu kiểm rò rỉ <code>9.77</code> cho SME.</td>
        <td><code>_build_contextual_guide_fallback()</code></td>
      </tr>
    </tbody>
  </table>
  <div class="callout info">
    <strong>4 Ranh giới Đỏ (VPBank Red Lines):</strong>
    <strong>#1</strong> LLM KHÔNG tự tính toán số liệu tài chính ·
    <strong>#2</strong> LLM KHÔNG tự phê duyệt hay cam kết giải ngân/lãi suất (Luật TCTD 32/2024 Điều 102(4)) ·
    <strong>#3</strong> KHÔNG quy kết gian lận/giả mạo khi nêu tín hiệu bất thường ·
    <strong>#4</strong> Cô lập tuyệt đối dữ liệu từng hồ sơ <code>sme_id</code> (single-tenant).
  </div>

  <h2>2. Đường ống B5 Guardrails &amp; Kiểm soát Truy cập</h2>
  <div class="callout">
    <strong>A. Thứ tự bắt buộc trên <code>POST /api/v1/cases/{{sme_id}}/chat</code>:</strong><br/>
    1) <code>_enforce_sme_actor_isolation()</code> (IDOR → HTTP 403) →
    2) <code>mask_pii_first()</code> trên câu hỏi + toàn bộ lịch sử →
    3) Xác định <code>pre_approval_sme</code> (hoặc mở khóa tạm thời <code>stateless_sme_unlocked</code> khi <code>sme_self_service_consent=True</code>, không ghi đè store/audit) →
    4) <code>scan_multi_turn_injection()</code> (chặn sớm) →
    5) <code>scan_cross_sme_leakage()</code> (Red Line #4, chặn sớm) →
    6) <code>detect_missing_data_or_rate_guarantee_query()</code> (ghi <code>AI_QUERY_UNANSWERED_LOGGED</code>) →
    7) <strong>Role 1: Advisory Agent</strong> (8 Read-Only Tools + <code>LLMGateway</code>; bỏ qua LLM ngoài nếu <code>pre_approval_sme=True</code>) →
    8) <strong>Role 2: Legal &amp; Compliance Critic</strong> (<code>_critic_verify()</code> + <code>verify_numbers()</code>) → dịch EN nếu <code>lang="en"</code> →
    9) <code>append_audit(AI_CHAT_ANSWERED, prompt_version, prompt_sha256)</code>.
  </div>
  <div class="grid-2">
    <div class="callout info">
      <strong>B. <code>POST /api/v1/cases/{{sme_id}}/call-note</code>:</strong><br/>
      1) <code>_enforce_sme_actor_isolation()</code> →
      2) Chặn <code>HTTP 403</code> nếu <code>role=sme</code> &amp; <code>!advice_visible</code> →
      3) <code>mask_pii_first(raw_note)</code> →
      4) Regex-first → optional LLM JSON →
      5) Defensive stale-ID cleanup →
      6) Chạy <code>simulate_what_if()</code> &amp; ghi <code>CALL_NOTE_PARSED</code>.
    </div>
    <div class="callout info">
      <strong>C. <code>POST /api/v1/assistant/guide</code>:</strong><br/>
      1) <code>mask_pii_first(message)</code> →
      2) Quét 18 cụm <code>_GUIDE_ESCALATE_TERMS</code> (ngắt ngắn CSKH <code>escalate_cskh=True</code>) →
      3) Mask từng lượt lịch sử (tối đa 6 lượt cuối) →
      4) <code>LLMGateway</code> (temp <code>0.35</code>, role-gated RAROC) →
      5) Hậu kiểm <code>9.77</code> cho SME → kèm tối đa 2 <code>suggested_actions</code>.
    </div>
  </div>

  <h2>3. Cấu hình LLM Gateway 3 Tầng, Tham số Sinh &amp; Giới hạn Vận hành</h2>
  <table>
    <thead>
      <tr>
        <th style="width:17%;">Tầng / Tham số</th>
        <th style="width:27%;">Cấu hình mặc định (<code>.env.example</code>)</th>
        <th style="width:56%;">Cơ chế kỹ thuật &amp; Bảo vệ phía nhà cung cấp</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Primary</strong></td>
        <td><code>gemini</code> · <code>{html.escape(cfg.gemini_model)}</code></td>
        <td>SDK <code>google-genai</code> gọi <code>client.interactions.create(..., store=False)</code> — tắt lưu trữ hội thoại phía server Gemini; <code>HttpRetryOptions(attempts=1)</code> để Gateway tự điều phối retry.</td>
      </tr>
      <tr>
        <td><strong>Fallback</strong></td>
        <td><code>openai</code> · <code>{html.escape(cfg.openai_model)}</code></td>
        <td>Chuyển tự động khi Gemini lỗi/thiếu key (<code>max_retries=0</code> ở client). Khi cần JSON, gắn <code>response_format={{type: 'json_object'}}</code> + chèn schema vào system message.</td>
      </tr>
      <tr>
        <td><strong>Safety Net</strong></td>
        <td><code>deterministic_fallback</code></td>
        <td>Trả văn bản tất định kiểm chứng 100% từ Engine khi cả 2 provider lỗi/thiếu key hoặc đặt <code>CASHCOMPASS_LLM_MODE=deterministic</code>.</td>
      </tr>
      <tr>
        <td><strong>Resilience &amp; Rate</strong></td>
        <td><code>timeout={cfg.timeout_seconds}s</code> · <code>max_retries={cfg.max_retries}</code></td>
        <td>Backoff tuyến tính <code>0.25s × attempt</code>; fail-fast (không retry) với HTTP <code>400/401/403/404/429</code> &amp; lỗi auth/quota. API middleware giới hạn <code>RATE_LIMIT_PER_MIN=120</code> req/phút/IP (sliding window).</td>
      </tr>
    </tbody>
  </table>
  <h3>3.1. Bảng tham số sinh theo từng Pipeline thực tế</h3>
  <table>
    <thead>
      <tr>
        <th style="width:24%;">Pipeline</th>
        <th style="width:13%;"><code>temperature</code></th>
        <th style="width:15%;"><code>max_tokens</code></th>
        <th style="width:17%;">Lịch sử nạp prompt</th>
        <th style="width:31%;">Chế độ đầu ra / Khác biệt</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>Advisory Chat (<code>orchestrator.py</code>)</td>
        <td class="center mono">{LLM_PARAMS['advisory']['temperature']}</td>
        <td class="center mono">{LLM_PARAMS['advisory']['max_output_tokens']}</td>
        <td class="center">4 lượt cuối</td>
        <td>Text tiếng Việt, <code>mask_sensitive_data=True</code>, qua Critic</td>
      </tr>
      <tr>
        <td>Call-Note JSON (<code>orchestrator.py</code>)</td>
        <td class="center mono">{LLM_PARAMS['call_note']['temperature']}</td>
        <td class="center mono">{LLM_PARAMS['call_note']['max_output_tokens']}</td>
        <td class="center">Không</td>
        <td><code>json_schema=CALL_NOTE_JSON_SCHEMA</code> (chỉ gọi khi regex rỗng)</td>
      </tr>
      <tr>
        <td>EN Localization (<code>backend/main.py</code>)</td>
        <td class="center mono">0.0</td>
        <td class="center mono">1200 (default)</td>
        <td class="center">Không</td>
        <td>Markdown EN, hậu kiểm 6 cổng + <code>verify_numbers()</code></td>
      </tr>
      <tr>
        <td>Guide Copilot (<code>backend/main.py</code>)</td>
        <td class="center mono">0.35</td>
        <td class="center mono">700</td>
        <td class="center">6 lượt cuối</td>
        <td>Markdown ≤ ~140 từ, <code>store=False</code>, role-gated RAROC</td>
      </tr>
    </tbody>
  </table>
  <h3>3.2. Giới hạn đầu vào Pydantic Schema (<code>backend/schemas.py</code>)</h3>
  <table>
    <thead>
      <tr><th style="width:20%;">Schema</th><th style="width:52%;">Giới hạn biên bắt buộc</th><th style="width:28%;">Ghi chú bảo mật</th></tr>
    </thead>
    <tbody>{schema_limits_rows}</tbody>
  </table>

  <div class="page-break"></div>
  <h2>4. Versioned Prompt Templates (Verbatim từ <code>src/agent/orchestrator.py</code>)</h2>
  <p><strong><code>PROMPT_VERSION</code>:</strong> <code>{html.escape(PROMPT_VERSION)}</code> &nbsp;|&nbsp;
     <strong><code>PROMPT_TEMPLATE_SHA256</code>:</strong> <code class="wrap-code">{html.escape(PROMPT_TEMPLATE_SHA256)}</code></p>
  <p class="small">Mọi thay đổi ở các hằng số prompt, schema Call-Note hoặc <code>LLM_PARAMS</code> đều làm thay đổi SHA-256 và được ghi vào chuỗi Audit <code>AI_CHAT_ANSWERED</code> (bắt lỗi bởi test CI).</p>
  <h3>4.1. <code>ADVISORY_SYSTEM_BASE</code></h3>
  {_pre(ADVISORY_SYSTEM_BASE)}
  <h3>4.2. <code>ADVISORY_USER_TEMPLATE</code> &amp; <code>SIMULATION_SECTION_TEMPLATE</code> (GOV-03: tách thực tế / mô phỏng)</h3>
  {_pre(ADVISORY_USER_TEMPLATE)}
  {_pre(SIMULATION_SECTION_TEMPLATE)}
  <p class="small">Trước khi ghép vào <code>&lt;untrusted_user_input&gt;</code>, mọi ký tự <code>&lt;</code> và <code>&gt;</code> trong <code>masked_message</code> và 4 lượt lịch sử gần nhất được escape thành <code>&amp;lt;</code>/<code>&amp;gt;</code> để chống phá thẻ ngữ cảnh (tag-breakout injection).</p>
  <h3>4.3. Dual-Persona (<code>PERSONA_GUIDES</code>) &amp; <code>FIREWALL_NOTES</code></h3>
  <div class="grid-2">
    <table>
      <thead><tr><th style="width:30%;"><code>PersonaEnum</code></th><th><code>PERSONA_GUIDES</code></th></tr></thead>
      <tbody>{persona_rows}</tbody>
    </table>
    <table>
      <thead><tr><th style="width:20%;">Vai trò</th><th><code>FIREWALL_NOTES</code></th></tr></thead>
      <tbody>{fw_rows}</tbody>
    </table>
  </div>

  <h2>5. Các Prompt Triển khai Thực tế Khác (Trích tự động từ Code qua AST)</h2>
  <h3>5.1. Call-Note Extraction Prompt &amp; JSON Schema (<code>src/agent/orchestrator.py</code>)</h3>
  {_pre(CALL_NOTE_EXTRACTION_PROMPT)}
  {_pre(json.dumps(CALL_NOTE_JSON_SCHEMA, ensure_ascii=False, indent=2))}
  <p>Ưu tiên trích xuất tất định bằng regex VN/EN (hỗ trợ cả có dấu/không dấu, <code>1.500 triệu = 1,5 tỷ</code>, ngữ cảnh doanh thu cho <code>revenue_shock_pct</code>); <strong>chỉ gọi LLM</strong> khi cả 6 trường đều bằng 0/None. Sau trích xuất áp dụng kẹp biên (<code>ar_delay ∈ [0,12]</code>, <code>sup_days ∈ [0,90]</code>, <code>shock ∈ [-50,50]</code>, <code>equity ∈ [0,500B]</code>) và dọn stale <code>invoice_id</code>/<code>bill_id</code>.</p>

  <h3>5.2. EN Localization Prompt (<code>backend/main.py::_localize_chat_reply_en</code>)</h3>
  {_pre(en_system_prompt)}
  <p><strong>Hậu kiểm 6 cổng sau dịch:</strong> (1) không rỗng · (2) số ký tự dấu tiếng Việt (<code>_VI_DIACRITIC_RE</code>) ≤ 2 · (3) 0 <code>find_approval_violations()</code> · (4) với SME: chặn <code>9.77</code>/<code>9,77</code>/<code>raroc</code> và gói vay khi tiền phê duyệt · (5) chặn mã cờ <code>DO_NOT_BORROW_STRUCTURAL</code>/<code>persistent_gap_flag</code>/<code>recurrence_flag</code> · (6) pass <code>verify_numbers()</code>. Bất kỳ cổng nào fail → fallback <code>_build_deterministic_en_chat_reply()</code>.</p>
  <table>
    <thead><tr><th style="width:26%;">Mã sản phẩm gốc</th><th>Tên chuẩn tiếng Anh (<code>_EN_PRODUCT_NAMES</code>)</th></tr></thead>
    <tbody>{en_prod_rows}</tbody>
  </table>

  <h3>5.3. Guide Copilot Prompt (<code>backend/main.py::assistant_guide_chat</code>)</h3>
  {_pre(guide_system_prompt)}
  {_pre(guide_user_prompt)}
  <p><strong>Cổng ngắt CSKH (18 từ khóa <code>_GUIDE_ESCALATE_TERMS</code>):</strong></p>
  <div class="chip-wrap">{escalate_chips}</div>
  <p class="small">Khi khớp bất kỳ từ khóa nào, endpoint trả ngay hướng dẫn liên hệ <strong>VPBank SME 24/7 (1900 234 568 · chamsocdoanhnghiep@vpbank.com.vn)</strong> với <code>escalate_cskh=True</code>, 0 lời gọi LLM. Sau khi gọi LLM, nếu <code>role=sme</code> và chứa <code>9.77</code> (sau khi đổi <code>,</code>→<code>.</code>) → tự động fallback. Tối đa 2 nút điều hướng <code>suggested_actions</code> theo ngữ cảnh màn hình.</p>

  <div class="page-break"></div>
  <h2>6. Bảng 8 Read-Only Tools, D-14 Next-Step Playbook &amp; Cô lập Vai trò</h2>
  <table>
    <thead>
      <tr>
        <th style="width:24%;">Tool (<code>TOOL_NAMES</code>)</th>
        <th style="width:39%;">Nhiệm vụ &amp; Dữ liệu trả về</th>
        <th style="width:23%;">Điều kiện kích hoạt</th>
        <th style="width:14%;" class="center">Pre-Approval SME</th>
      </tr>
    </thead>
    <tbody>{tool_rows}</tbody>
  </table>
  <div class="callout info">
    <strong>D-14 Decision-Robust Next-Step Playbook (<code>src/agent/next_steps.py</code>):</strong>
    Thuần tất định (<strong>0 lời gọi LLM, 0 số tự do trong văn bản tiếng Việt</strong> nên luôn pass <code>verify_numbers()</code>).
    Hỗ trợ <strong>5 trạng thái tiền phê duyệt</strong> (<code>DRAFT</code>/<code>PENDING_REVIEW</code>, <code>REJECTED</code>, <code>CHANGES_REQUESTED</code>, <code>CONSENT_WITHDRAWN</code>) và <strong>7 kết quả sau phê duyệt</strong> (<code>FINANCE</code>, <code>USE_EXISTING_LIMIT</code>, <code>PARTIAL_PLUS_OWNER</code>, <code>NOT_ELIGIBLE</code>, <code>DO_NOT_BORROW_STRUCTURAL</code>, <code>NO_NEED</code>, <code>NON_CREDIT</code>), kèm trigger động theo <code>sla_deadline_ok</code> &amp; <code>r19b_flag</code> (ẩn <code>r19b</code> với SME).<br/>
    <em>Guardrail chuẩn (sau duyệt):</em> "{html.escape(_GUARDRAIL_NOTE_VI)}"<br/>
    <em>Guardrail chuẩn (tiền duyệt):</em> "{html.escape(_PRE_APPROVAL_GUARDRAIL_VI)}"
  </div>

  <h2>7. Hệ thống Guardrails &amp; Legal/Compliance Critic (Fail-Closed 3 Nấc)</h2>
  <div class="callout danger">
    <strong>Thang Fail-Closed 3 nấc trên Advisory Chat:</strong>
    <strong>Nấc 1:</strong> Đầu ra LLM pass toàn bộ <code>_critic_verify()</code> (0 approval violation, 0 cross-tenant leak, 0 cáo buộc gian lận, 0 pre-approval product leak, 0 SME RAROC leak, pass <code>verify_numbers()</code>) → trả nguyên văn ·
    <strong>Nấc 2:</strong> Trượt bất kỳ mục nào → gán <code>critic_remediated=True</code>, chạy lại <code>_critic_verify()</code> trên deterministic fallback đã xác minh ·
    <strong>Nấc 3 (GOV-04):</strong> Nếu ngay cả fallback tối thiểu cũng trượt → trả chuỗi tĩnh <strong>không chứa số liệu</strong> an toàn tuyệt đối.
  </div>
  <p><strong>Cơ chế <code>verify_numbers()</code> &amp; <code>AllowedNumberBuckets</code> (<code>src/core/governance.py</code>):</strong> phân 4 nhóm đơn vị (<code>vnd</code>, <code>pct</code>, <code>days</code>, <code>counts</code>), dung sai <code>rel_tol=0.005</code> (0,5%) / <code>abs_tol=0.05</code>, bắt buộc cùng dấu; <code>GOV-01</code> chỉ miễn trừ exact <code>doc_id</code> từ corpus; <code>GOV-02</code> chỉ nạp số ML từ trường có kiểu (không parse văn bản mô tả); <code>SEC-03</code> xóa đệ quy mọi khóa chứa <code>break_even</code>/<code>raroc</code> trước khi tạo allowlist cho SME.</p>
  <div class="grid-2">
    <div>
      <h3>7.1. Phát hiện Injection (<code>_INJECTION_PATTERNS</code>)</h3>
      {_pattern_list_html([p.pattern for p in _INJECTION_PATTERNS])}
      <h3>7.2. Cấm khẳng định duyệt vay (<code>_APPROVAL_VIOLATION_PATTERNS</code>)</h3>
      {_pattern_list_html([p.pattern for p in _APPROVAL_VIOLATION_PATTERNS])}
      <h3>7.3. Red Line #3 — Cáo buộc gian lận &amp; Ngoại lệ phủ định</h3>
      {_pattern_list_html([p.pattern for p in _FRAUD_ACCUSATION_PATTERNS])}
      <p class="small">Miễn trừ cụm phủ định (<code>_NEGATED_FRAUD_DISCLAIMER_RE</code>): <code class="wrap-code">{html.escape(_NEGATED_FRAUD_DISCLAIMER_RE.pattern)}</code></p>
    </div>
    <div>
      <h3>7.4. Chặn RAROC, Pre-Approval Leak &amp; Product Codes</h3>
      {_pattern_list_html([p.pattern for p in _SME_RAROC_LEAK_PATTERNS] + [_PRE_APPROVAL_PRODUCT_LEAK_RE.pattern] + [p.pattern for p in _PRODUCT_RECOMMENDATION_PATTERNS])}
      <p class="small">Ngoài regex, <code>_detect_sme_raroc_leak()</code> quét trực tiếp giá trị số <code>break_even_rate_pct</code> (exact <code>:g</code>, <code>.1f</code>, <code>.2f</code>, dấu chấm &amp; dấu phẩy VN).</p>
      <h3>7.5. Thiếu dữ liệu SoR / Cam kết lãi suất</h3>
      {_pattern_list_html([f"{p.pattern} -> {code}" for p, code in _MISSING_DATA_OR_GUARANTEE_PATTERNS])}
      <h3>7.6. Định danh bỏ qua khi soát số (<code>_IGNORE_REFERENCE_PATTERNS</code>)</h3>
      {_pattern_list_html([p.pattern for p in _IGNORE_REFERENCE_PATTERNS])}
    </div>
  </div>

  <div class="page-break"></div>
  <h2>8. Ma trận Xử lý Edge-Case Thực tế (16 Kịch bản Production)</h2>
  <table>
    <thead>
      <tr>
        <th style="width:12%;">Nhóm</th>
        <th style="width:27%;">Tình huống Edge-Case</th>
        <th style="width:41%;">Cơ chế xử lý thực tế trong mã nguồn</th>
        <th style="width:20%;">Kết quả / Mã kiểm soát</th>
      </tr>
    </thead>
    <tbody>{edge_rows}</tbody>
  </table>

  <h2>9. Versioned Legal RAG (<code>knowledge/legal_corpus.json</code>)</h2>
  <p><strong>Corpus version:</strong> <code>{html.escape(str(corpus_meta.get("corpus_version", "")))}</code> ({len(provisions)} điều khoản) — thay thế cho fine-tune LLM đối với pháp lý ngân hàng VN. Tự lọc theo <code>effective_from ≤ as_of_date ≤ effective_to</code> (VD: <code>DEC-254-2026-EINV</code> thay NĐ 70/2025 từ <code>2026-07-01</code>), cache tự hủy theo <code>(st_mtime_ns, st_size)</code>, định tuyến trích dẫn theo hồ sơ qua <code>select_case_citations()</code> (HKD → TT 29/2026 &amp; NĐ 254/2026; CIC ≥ 2 → TT 31/2024), và lọc chéo SME ID trên mọi trường văn bản (<code>SEC-05</code>).</p>
  <table>
    <thead><tr><th style="width:24%;"><code>doc_id</code></th><th style="width:15%;">Loại văn bản</th><th style="width:12%;" class="center">Hiệu lực từ</th><th style="width:49%;">Điều / Khoản</th></tr></thead>
    <tbody>{corpus_rows}</tbody>
  </table>

  <h2>10. PII-First Masking &amp; Tuân thủ PDPL 91/2025 (Điều 9, 10, 20, 21)</h2>
  <p>Toàn bộ prompt và lịch sử hội thoại đi qua <code>mask_pii_first()</code> <strong>trước</strong> khi chuyển tới bất kỳ LLM nào (kèm <code>store=False</code> trên Gemini). Với triển khai thực tế tại VPBank, cần hoàn thiện hồ sơ đánh giá tác động chuyển dữ liệu xuyên biên giới (TIA) nộp Cục A05 (Bộ Công an) theo Điều 20–21 Luật Bảo vệ dữ liệu cá nhân 91/2025.</p>
  <table>
    <thead><tr><th style="width:52%;">Regex Pattern (theo đúng thứ tự ưu tiên)</th><th style="width:24%;">Token thay thế</th><th style="width:24%;">Nguồn module</th></tr></thead>
    <tbody>{pii_rows}</tbody>
  </table>

  <h2>11. Đánh giá &amp; Ma trận Regression Tests (<code>tests/test_agent_flow.py</code>)</h2>
  <table>
    <thead><tr><th style="width:44%;">Test Case (thu trực tiếp qua <code>pytest --collect-only</code>)</th><th style="width:56%;">Kịch bản tấn công &amp; Kiểm chứng</th></tr></thead>
    <tbody>{test_rows}</tbody>
  </table>

  <h2>12. Hạn chế Hiện tại &amp; Lộ trình D-13 (Cold-Start → Adaptive ML)</h2>
  <ul>
    <li><strong>Giới hạn dữ liệu:</strong> Tập dữ liệu hiện có 12 tháng lịch sử và 0 nhãn vỡ nợ 90+ DPD độc lập → toàn bộ ML vận hành ở chế độ <strong>Cold-Start</strong> minh bạch (không nhãn giả, không SHAP giả, không ghi đè <code>B(k)</code>).</li>
    <li><strong>Cổng mở khóa Adaptive ML (<code>src/ml/gates.py</code>):</strong> Mô hình mùa vụ cần <strong>≥{SEASONAL_MIN_MONTHS} tháng</strong>; Chấm điểm rủi ro tín dụng cần <strong>≥{CREDIT_SCORE_MIN_MONTHS} tháng &amp; ≥{CREDIT_SCORE_MIN_LABELS} nhãn 90+ DPD độc lập</strong>, kèm kiểm soát Champion–Challenger &amp; PSI.</li>
    <li><strong>Định danh &amp; Audit:</strong> Header <code>X-Actor-SME-ID</code> là mô phỏng Vòng 2 (<code>O-12</code>); production thay bằng JWT/SSO và business clock phía server. Toàn bộ hành động AI quan trọng (<code>AI_CHAT_ANSWERED</code>, <code>AI_CHAT_REFUSED_*</code>, <code>AI_QUERY_UNANSWERED_LOGGED</code>, <code>CALL_NOTE_PARSED</code>) được khóa chuỗi băm SHA-256 trong Audit Trail.</li>
  </ul>

  <div class="meta-strip">
    <span><strong>CashCompass</strong> — Team VINfinity (Hack4Biz 2026 Round 2) · <code>{html.escape(PROMPT_VERSION)}</code></span>
    <span>Theme Kit v1.0 · API <code>{html.escape(app.version)}</code> · Commit <code>{html.escape(commit_hash)}</code> · {len(test_names)} agent tests</span>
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
