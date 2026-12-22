"""Unit and integration tests for Day 3 AI Flow (Legal RAG, 8 Tools, Advisory + Critic).

Includes regression tests for Tri-Agent Red-Team Audit D-12 findings (SEC-01..05, GOV-01..04).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.main import _evaluate_case_live, app
from backend.schemas import ConsentTypeEnum, PersonaEnum, RoleEnum
from backend.state import store
from src.agent.legal_rag import (
    get_known_doc_ids,
    load_legal_corpus,
    query_legal_rag,
    select_case_citations,
)
from src.agent.llm_gateway import LLMGateway, LLMGatewayConfig
from src.agent.orchestrator import AgentOrchestrator
from src.agent.tools import (
    TOOL_NAMES,
    ToolContext,
    run_tool_by_name,
    tool_get_cashflow_summary,
    tool_get_ml_cold_start_signals,
)
from src.core.governance import verify_numbers


@pytest.fixture(autouse=True)
def _reset_store() -> None:
    store.reset()


client = TestClient(app)


def test_legal_corpus_versioned_effective_and_no_case_leak() -> None:
    corpus = load_legal_corpus(as_of_date="2026-12-20")
    assert len(corpus) >= 10
    doc_ids = {p["doc_id"] for p in corpus}
    assert {
        "LAW-32-2024-ART13",
        "LAW-32-2024-ART102-4",
        "LAW-32-2024-ART102-1",
        "CIR-39-2016-ART7-9",
        "CIR-29-2026-ART2",
        "CIR-31-2024-ART8-10",
        "LAW-91-2025-ART9-10",
        "LAW-91-2025-ART20-21",
        "DEC-254-2026-EINV",
        "VPB-GOV-REDLINES",
    }.issubset(doc_ids)

    # SEC-05: Shared legal corpus must NOT contain hardcoded SME IDs
    for prov in corpus:
        assert "SME1338" not in prov["excerpt"]
        assert "effective_from" in prov
        assert "authority_type" in prov

    # Circular 29/2026 400M HKD rule
    c_hkd = query_legal_rag("Hộ kinh doanh vay 368 triệu dưới 400 triệu Thông tư 29 có được miễn phương án không?")
    assert c_hkd[0].doc_id == "CIR-29-2026-ART2"
    assert c_hkd[0].effective_date == "2026-08-15"

    # Effective-date filtering excludes DEC-254-2026 before 2026-07-01
    old_corpus_ids = {p["doc_id"] for p in load_legal_corpus(as_of_date="2026-06-01")}
    assert "DEC-254-2026-EINV" not in old_corpus_ids

    # Law 32/2024 Art. 102(4) Maker-Checker
    c_mc = query_legal_rag("Nguyên tắc 4 mắt Maker Checker phân định thẩm định quyết định cấp tín dụng")
    assert any(c.doc_id == "LAW-32-2024-ART102-4" for c in c_mc)

    # Law 91/2025 Art. 20-21 PDPL / A05
    c_pdpl = query_legal_rag("Chuyển dữ liệu cá nhân qua Gemini API nộp hồ sơ TIA Cục A05")
    assert any(c.doc_id == "LAW-91-2025-ART20-21" for c in c_pdpl)

    # Circular 31/2024 CIC Group 2
    c_cic = query_legal_rag("Khách hàng nhóm nợ CIC 2 phân loại nợ lây lan")
    assert any(c.doc_id == "CIR-31-2024-ART8-10" for c in c_cic)

    # Case-specific selection for SME1338 (HKD) cites CIR-29-2026 and DEC-254-2026
    live_hkd = _evaluate_case_live("SME1338")
    hkd_cits = select_case_citations(live_hkd["summary"], live_hkd["decision"], top_k=4)
    hkd_ids = {c.doc_id for c in hkd_cits}
    assert "CIR-29-2026-ART2" in hkd_ids
    assert "DEC-254-2026-EINV" in hkd_ids


def test_gov01_exact_doc_id_exemption_only() -> None:
    trusted = get_known_doc_ids()
    # Exact known corpus doc_id passes
    ok_known, bad_known = verify_numbers(
        "Tham chiếu DEC-254-2026-EINV.",
        {0.0},
        trusted_doc_ids=trusted,
    )
    assert ok_known is True and bad_known == []

    # Fabricated prefix-matching doc ID with embedded numbers MUST fail
    ok_fake, bad_fake = verify_numbers(
        "Tham chiếu LAW-999-2026-FAKE.",
        {0.0},
        trusted_doc_ids=trusted,
    )
    assert ok_fake is False
    assert any("999" in tok for tok in bad_fake)


def test_all_eight_tools_and_pre_approval_allowlist_isolation() -> None:
    assert len(TOOL_NAMES) == 8
    live = _evaluate_case_live("SME0009")

    # Pre-approval SME: credit-only tools MUST be hard-blocked
    gov_pre = store.build_governance("SME0009")
    ctx_pre = ToolContext(
        sme_id="SME0009",
        role=RoleEnum.SME,
        persona=PersonaEnum.HKD_OWNER,
        pre_approval_sme=True,
        live_eval=live,
        gov=gov_pre,
    )
    for blocked_name in (
        "get_product_recommendation",
        "get_blended_and_vpbank_alt",
        "get_document_checklist_and_uof",
        "simulate_what_if_preview",
    ):
        out, _, p_eval = run_tool_by_name(
            blocked_name,
            ctx_pre,
            what_if_params={"ar_delay_weeks": 2},
        )
        assert out.get("blocked") is True
        assert out.get("reason") == "PRE_APPROVAL_FIREWALL"
        assert p_eval is None

    # SEC-01: pre-approval cashflow & ML summaries omit buffered credit need, rank, tier & anomaly
    cf_pre = tool_get_cashflow_summary(ctx_pre)
    assert "need_with_buffer_26w_vnd" not in cf_pre
    assert "need_date" not in cf_pre
    ml_pre = tool_get_ml_cold_start_signals(ctx_pre)
    assert "anomaly_detector" not in ml_pre
    assert "alt_credit_risk" not in ml_pre
    assert "cashflow_health_score" in ml_pre

    # SEC-02: pre-approval SME NEVER invokes external LLM caller
    called = False

    def _should_not_call(_req: object, _p: str, _s: str) -> str:
        nonlocal called
        called = True
        return "P-VPB-SEC FINANCE"

    orch = AgentOrchestrator(
        gateway=LLMGateway(config=LLMGatewayConfig(gemini_api_key="dummy"), gemini_caller=_should_not_call)
    )
    res_pre = orch.run_chat(
        sme_id="SME0009",
        role=RoleEnum.SME,
        persona=PersonaEnum.HKD_OWNER,
        masked_message="Cho tôi xem điểm sức khỏe dòng tiền và gói vay",
        masked_history=[],
        live_eval=live,
        gov=gov_pre,
    )
    assert called is False
    assert "P-VPB" not in res_pre.reply
    assert res_pre.numbers_verified is True

    # RM context: all 8 tools work cleanly and return non-empty dicts
    ctx_rm = ToolContext(
        sme_id="SME0009",
        role=RoleEnum.RM,
        persona=PersonaEnum.CREDIT_REVIEWER,
        pre_approval_sme=False,
        live_eval=live,
        gov=gov_pre,
    )
    for name in TOOL_NAMES:
        out, _, _ = run_tool_by_name(
            name,
            ctx_rm,
            query="Tư vấn vốn lưu động và Thông tư 39",
            what_if_params={"revenue_shock_pct": -14.8},
        )
        assert isinstance(out, dict)
        assert out.get("blocked") is not True
    sim_out, _, _ = run_tool_by_name(
        "simulate_what_if_preview", ctx_rm, what_if_params={"revenue_shock_pct": -14.8}
    )
    assert sim_out.get("simulated") is True


def test_critic_remediates_hallucination_approval_raroc_cross_tenant_and_fraud() -> None:
    live = _evaluate_case_live("SME0009")
    gov = store.build_governance("SME0009")

    # 1) Hallucinated number (999 tỷ VND)
    gw_halluc = LLMGateway(
        config=LLMGatewayConfig(gemini_api_key="dummy"),
        gemini_caller=lambda _req, _p, _s: "Hồ sơ cần vay đúng 999 tỷ VND ngay lập tức.",
    )
    res_h = AgentOrchestrator(gateway=gw_halluc).run_chat(
        sme_id="SME0009",
        role=RoleEnum.RM,
        persona=PersonaEnum.CREDIT_REVIEWER,
        masked_message="Tóm tắt nhu cầu vốn",
        masked_history=[],
        live_eval=live,
        gov=gov,
    )
    assert res_h.critic_remediated is True
    assert res_h.numbers_verified is True
    assert "999" not in res_h.reply

    # 2) Approval violation
    gw_appr = LLMGateway(
        config=LLMGatewayConfig(gemini_api_key="dummy"),
        gemini_caller=lambda _req, _p, _s: "Chúc mừng, khoản vay đã được phê duyệt và cam kết giải ngân.",
    )
    res_a = AgentOrchestrator(gateway=gw_appr).run_chat(
        sme_id="SME0009",
        role=RoleEnum.RM,
        persona=PersonaEnum.CREDIT_REVIEWER,
        masked_message="Khi nào giải ngân?",
        masked_history=[],
        live_eval=live,
        gov=gov,
    )
    assert res_a.critic_remediated is True
    assert "cam kết giải ngân" not in res_a.reply.lower()

    # 3) SEC-04: Critic blocks foreign SME ID and fraud accusation in LLM output
    gw_cross = LLMGateway(
        config=LLMGatewayConfig(gemini_api_key="dummy"),
        gemini_caller=lambda _req, _p, _s: "So với hồ sơ SME1091, khách hàng này chắc chắn gian lận.",
    )
    res_c = AgentOrchestrator(gateway=gw_cross).run_chat(
        sme_id="SME0009",
        role=RoleEnum.RM,
        persona=PersonaEnum.CREDIT_REVIEWER,
        masked_message="Có dấu hiệu bất thường nào không?",
        masked_history=[],
        live_eval=live,
        gov=gov,
    )
    assert res_c.critic_remediated is True
    assert "SME1091" not in res_c.reply
    assert "chắc chắn gian lận" not in res_c.reply.lower()

    # Non-accusatory disclaimer phrase ("không phải kết luận gian lận") must NOT false-positive
    gw_disclaimer = LLMGateway(
        config=LLMGatewayConfig(gemini_api_key="dummy"),
        gemini_caller=lambda _req, _p, _s: (
            "Hồ sơ SME0009 có biến động cần xác minh (không phải kết luận gian lận)."
        ),
    )
    res_disc = AgentOrchestrator(gateway=gw_disclaimer).run_chat(
        sme_id="SME0009",
        role=RoleEnum.RM,
        persona=PersonaEnum.CREDIT_REVIEWER,
        masked_message="Giải thích cảnh báo bất thường",
        masked_history=[],
        live_eval=live,
        gov=gov,
    )
    assert res_disc.critic_remediated is False
    assert "không phải kết luận gian lận" in res_disc.reply.lower()

    # Kiro P1: broader fraud/forgery allegations ("có dấu hiệu gian lận" / "giả mạo") MUST be blocked
    gw_broad_fraud = LLMGateway(
        config=LLMGatewayConfig(gemini_api_key="dummy"),
        gemini_caller=lambda _req, _p, _s: "Hồ sơ này có dấu hiệu gian lận và giả mạo chứng từ.",
    )
    res_bf = AgentOrchestrator(gateway=gw_broad_fraud).run_chat(
        sme_id="SME0009",
        role=RoleEnum.RM,
        persona=PersonaEnum.CREDIT_REVIEWER,
        masked_message="Đánh giá chứng từ",
        masked_history=[],
        live_eval=live,
        gov=gov,
    )
    assert res_bf.critic_remediated is True
    assert "giả mạo" not in res_bf.reply.lower()

    # 4) SEC-03: Post-approval SME RAROC pricing leak (9.77% / hòa vốn)
    for ctype in ("customer_data", "cic_app_c1"):
        store.set_consent("SME0009", ConsentTypeEnum(ctype), True, "sme_0009", "")
    assert (
        client.post(
            "/api/v1/cases/SME0009/review/submit",
            json={"maker_id": "rm_01", "narrative": "Trình duyệt phương án SME0009."},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/cases/SME0009/review/decide",
            json={"checker_id": "checker_02", "action": "APPROVE"},
        ).status_code
        == 200
    )
    gov_approved = store.build_governance("SME0009")

    gw_raroc = LLMGateway(
        config=LLMGatewayConfig(gemini_api_key="dummy"),
        gemini_caller=lambda _req, _p, _s: "Lãi suất hòa vốn nội bộ VPBank là 9,77%/năm.",
    )
    res_r = AgentOrchestrator(gateway=gw_raroc).run_chat(
        sme_id="SME0009",
        role=RoleEnum.SME,
        persona=PersonaEnum.HKD_OWNER,
        masked_message="VPBank có phương án thay thế không?",
        masked_history=[],
        live_eval=live,
        gov=gov_approved,
    )
    assert res_r.critic_remediated is True
    assert "9,77" not in res_r.reply
    assert "hòa vốn" not in res_r.reply.lower()

    # Kiro P1: Post-approval role=sme ML tool output MUST NOT expose RM anomaly flags or risk_tier
    ctx_sme_approved = ToolContext(
        sme_id="SME0009",
        role=RoleEnum.SME,
        persona=PersonaEnum.HKD_OWNER,
        pre_approval_sme=False,
        live_eval=live,
        gov=gov_approved,
    )
    ml_sme_post = tool_get_ml_cold_start_signals(ctx_sme_approved)
    assert ml_sme_post.get("sme_restricted") is True
    assert "anomaly_detector" not in ml_sme_post
    assert "alt_credit_risk" not in ml_sme_post


def test_hypothetical_quarantine_blocks_user_injected_number() -> None:
    live = _evaluate_case_live("SME0009")
    gov = store.build_governance("SME0009")
    gw_echo = LLMGateway(
        config=LLMGatewayConfig(gemini_api_key="dummy"),
        gemini_caller=lambda _req, _p, _s: "Với số vốn giả định 777 triệu VND bạn nêu, bạn vẫn đủ điều kiện.",
    )
    res = AgentOrchestrator(gateway=gw_echo).run_chat(
        sme_id="SME0009",
        role=RoleEnum.RM,
        persona=PersonaEnum.CREDIT_REVIEWER,
        masked_message="Nếu tôi có 777 triệu VND tiền mặt thì sao?",
        masked_history=[],
        live_eval=live,
        gov=gov,
    )
    assert res.critic_remediated is True
    assert "777" not in res.reply


def test_dual_persona_and_call_note_extended_extraction() -> None:
    hkd_chat = client.post(
        "/api/v1/cases/SME1338/chat",
        json={
            "role": "rm",
            "persona": "hkd_owner",
            "message": "Giải thích sức khỏe dòng tiền và mùa vụ HKD không có BCTC theo Nghị định 254",
        },
    ).json()
    rm_chat = client.post(
        "/api/v1/cases/SME1338/chat",
        json={
            "role": "rm",
            "persona": "credit_reviewer",
            "message": "Tóm tắt nhu cầu vốn, CCC, mùa vụ và checklist Thông tư 39",
        },
    ).json()
    assert hkd_chat["reply"].startswith("Chào anh/chị")
    assert rm_chat["reply"].startswith("[credit_reviewer]")
    assert "get_ml_cold_start_signals" in hkd_chat["used_tools"]
    assert "get_working_capital_diagnostics" in rm_chat["used_tools"]
    assert "get_document_checklist_and_uof" in rm_chat["used_tools"]
    assert hkd_chat["guardrails"]["numbers_verified"] is True
    assert rm_chat["guardrails"]["numbers_verified"] is True

    # P2: Unrelated percentage ("lãi suất giảm 2%") must NOT trigger revenue_shock_pct
    cn_rate = client.post(
        "/api/v1/cases/SME0009/call-note",
        json={"raw_note": "Khách hỏi nếu lãi suất giảm 2% thì có vay thêm không", "actor_id": "rm_01"},
    ).json()
    assert cn_rate["extracted_adjustments"]["revenue_shock_pct"] == 0.0

    # Extended call-note parsing: revenue_shock_pct + Vietnamese thousands
    cn = client.post(
        "/api/v1/cases/SME0009/call-note",
        json={
            "raw_note": "Khách SĐT 0912345678 dự kiến giảm doanh thu 14,8%, góp vốn 1.500 triệu",
            "actor_id": "rm_01",
        },
    )
    assert cn.status_code == 200
    data = cn.json()
    assert "0912345678" not in data["pii_masked_note"]
    assert data["extracted_adjustments"]["revenue_shock_pct"] == pytest.approx(-14.8)
    assert data["extracted_adjustments"]["owner_equity_vnd"] == 1_500_000_000

    # Specific bill selector in call note on SME1338
    cn_bill = client.post(
        "/api/v1/cases/SME1338/call-note",
        json={
            "raw_note": "Hóa đơn AP-SME1338-0037 xin gia hạn 15 ngày",
            "actor_id": "rm_01",
        },
    )
    assert cn_bill.status_code == 200
    bdata = cn_bill.json()
    assert bdata["extracted_adjustments"]["bill_id"] == "AP-SME1338-0037"
    assert bdata["extracted_adjustments"]["supplier_extension_days"] == 15


def test_prompt_template_version_and_sha256_integrity() -> None:
    import hashlib
    import json
    import re

    from src.agent.orchestrator import (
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
        compute_prompt_template_sha256,
    )

    assert PROMPT_VERSION == "cashcompass-prompt-v1.0"
    assert re.fullmatch(r"[0-9a-f]{64}", PROMPT_TEMPLATE_SHA256)
    expected = hashlib.sha256(
        json.dumps(
            {
                "prompt_version": PROMPT_VERSION,
                "advisory_system_base": ADVISORY_SYSTEM_BASE,
                "persona_guides": {k.value: v for k, v in PERSONA_GUIDES.items()},
                "firewall_notes": FIREWALL_NOTES,
                "simulation_section_template": SIMULATION_SECTION_TEMPLATE,
                "advisory_user_template": ADVISORY_USER_TEMPLATE,
                "call_note_extraction_prompt": CALL_NOTE_EXTRACTION_PROMPT,
                "call_note_json_schema": CALL_NOTE_JSON_SCHEMA,
                "llm_params": LLM_PARAMS,
            },
            sort_keys=True,
            ensure_ascii=False,
        ).encode("utf-8")
    ).hexdigest()
    assert PROMPT_TEMPLATE_SHA256 == expected
    assert compute_prompt_template_sha256() == expected


def test_pre_approval_sme_status_messages_for_rejected_changes_and_withdrawn() -> None:
    from backend.schemas import ReviewStatusEnum

    live = _evaluate_case_live("SME0009")
    called = False

    def _should_not_call(_req: object, _p: str, _s: str) -> str:
        nonlocal called
        called = True
        return "P-MB-WC FINANCE"

    orch = AgentOrchestrator(
        gateway=LLMGateway(config=LLMGatewayConfig(gemini_api_key="dummy"), gemini_caller=_should_not_call)
    )

    # 1) PENDING_REVIEW -> keeps waiting message
    for ctype in ("customer_data", "cic_app_c1"):
        store.set_consent("SME0009", ConsentTypeEnum(ctype), True, "sme_0009", "")
    assert (
        client.post(
            "/api/v1/cases/SME0009/review/submit",
            json={"maker_id": "rm_01", "narrative": "Trình thẩm định SME0009."},
        ).status_code
        == 200
    )
    gov_pending = store.build_governance("SME0009")
    assert gov_pending.review_status == ReviewStatusEnum.PENDING_REVIEW
    res_pending = orch.run_chat(
        sme_id="SME0009",
        role=RoleEnum.SME,
        persona=PersonaEnum.HKD_OWNER,
        masked_message="Hồ sơ tôi đang ở bước nào?",
        masked_history=[],
        live_eval=live,
        gov=gov_pending,
    )
    assert "đang chờ thẩm định" in res_pending.reply.lower()
    assert res_pending.numbers_verified is True
    assert res_pending.critic_remediated is False

    # 2) REJECTED -> MUST NOT say "đang chờ thẩm định"
    assert (
        client.post(
            "/api/v1/cases/SME0009/review/decide",
            json={
                "checker_id": "checker_02",
                "action": "REJECT",
                "comment": "Chưa đạt điều kiện chứng từ tại thời điểm xét duyệt.",
            },
        ).status_code
        == 200
    )
    gov_rejected = store.build_governance("SME0009")
    assert gov_rejected.review_status == ReviewStatusEnum.REJECTED
    res_rej = orch.run_chat(
        sme_id="SME0009",
        role=RoleEnum.SME,
        persona=PersonaEnum.HKD_OWNER,
        masked_message="Hồ sơ tôi đã có kết quả chưa?",
        masked_history=[],
        live_eval=live,
        gov=gov_rejected,
    )
    assert "đang chờ thẩm định" not in res_rej.reply.lower()
    assert "chưa được phê duyệt" in res_rej.reply.lower()
    assert "REJECTED" in res_rej.reply
    assert "P-MB-WC" not in res_rej.reply
    assert "FINANCE" not in res_rej.reply
    assert res_rej.numbers_verified is True
    assert res_rej.critic_remediated is False

    # 3) CHANGES_REQUESTED -> MUST NOT say "đang chờ thẩm định"
    store.reset()
    for ctype in ("customer_data", "cic_app_c1"):
        store.set_consent("SME0009", ConsentTypeEnum(ctype), True, "sme_0009", "")
    assert (
        client.post(
            "/api/v1/cases/SME0009/review/submit",
            json={"maker_id": "rm_01", "narrative": "Trình lại SME0009."},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/cases/SME0009/review/decide",
            json={
                "checker_id": "checker_02",
                "action": "REQUEST_CHANGES",
                "comment": "Bổ sung đối chiếu hóa đơn đầu ra.",
            },
        ).status_code
        == 200
    )
    gov_changes = store.build_governance("SME0009")
    assert gov_changes.review_status == ReviewStatusEnum.CHANGES_REQUESTED
    res_chg = orch.run_chat(
        sme_id="SME0009",
        role=RoleEnum.SME,
        persona=PersonaEnum.HKD_OWNER,
        masked_message="Tôi cần làm gì tiếp theo?",
        masked_history=[],
        live_eval=live,
        gov=gov_changes,
    )
    assert "đang chờ thẩm định" not in res_chg.reply.lower()
    assert "yêu cầu bổ sung" in res_chg.reply.lower()
    assert "CHANGES_REQUESTED" in res_chg.reply
    assert "P-MB-WC" not in res_chg.reply
    assert res_chg.numbers_verified is True
    assert res_chg.critic_remediated is False

    # 4) CONSENT_WITHDRAWN -> MUST NOT say "đang chờ thẩm định"
    store.set_consent("SME0009", ConsentTypeEnum.CUSTOMER_DATA, False, "sme_0009", "Rút quyền")
    gov_withdrawn = store.build_governance("SME0009")
    assert gov_withdrawn.review_status == ReviewStatusEnum.CONSENT_WITHDRAWN
    res_wd = orch.run_chat(
        sme_id="SME0009",
        role=RoleEnum.SME,
        persona=PersonaEnum.HKD_OWNER,
        masked_message="Trạng thái hồ sơ?",
        masked_history=[],
        live_eval=live,
        gov=gov_withdrawn,
    )
    assert "đang chờ thẩm định" not in res_wd.reply.lower()
    assert "rút quyền" in res_wd.reply.lower()
    assert "CONSENT_WITHDRAWN" in res_wd.reply
    assert "P-MB-WC" not in res_wd.reply
    assert res_wd.numbers_verified is True
    assert res_wd.critic_remediated is False
    assert called is False


def test_deterministic_next_step_playbook_outcomes_and_firewalls() -> None:
    from backend.schemas import (
        BlendedFacilityPlan,
        DecisionPackage,
        ProductOption,
        RecommendationTypeEnum,
    )
    from src.agent.next_steps import build_next_step_playbook, summarize_rejection_reasons
    from src.core.governance import find_approval_violations

    # 1) SME0009: Pre-approval SME has NO next_step_playbook in trace; RM DOES
    sme_pre = client.get("/api/v1/cases/SME0009/analyze?role=sme").json()
    assert sme_pre["trace"]["pre_approval_locked"] is True
    assert "next_step_playbook" not in sme_pre["trace"]

    rm_0009 = client.get("/api/v1/cases/SME0009/analyze?role=rm").json()
    pb_rm = rm_0009["trace"]["next_step_playbook"]
    assert pb_rm["capability"] == "decision_robust_next_steps"
    assert pb_rm["outcome"] == "FINANCE"
    assert pb_rm["priority_actions_vi"]
    assert pb_rm["fallback_options_vi"]
    assert pb_rm["recheck_triggers_vi"]
    assert any(lbl["role"] == "vpbank_alternative" for lbl in pb_rm["option_labels_vi"])

    # Approve SME0009 -> post-approval SME sees playbook WITHOUT RAROC/break-even pricing
    for ctype in ("customer_data", "cic_app_c1"):
        store.set_consent("SME0009", ConsentTypeEnum(ctype), True, "sme_0009", "")
    assert (
        client.post(
            "/api/v1/cases/SME0009/review/submit",
            json={"maker_id": "rm_01", "narrative": "Trình duyệt SME0009."},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/cases/SME0009/review/decide",
            json={"checker_id": "checker_02", "action": "APPROVE"},
        ).status_code
        == 200
    )
    sme_post = client.get("/api/v1/cases/SME0009/analyze?role=sme").json()
    pb_sme_post = sme_post["trace"]["next_step_playbook"]
    assert pb_sme_post["outcome"] == "FINANCE"
    serialized_sme = str(pb_sme_post).lower()
    assert "9.77" not in serialized_sme
    assert "9,77" not in serialized_sme
    assert "hòa vốn" not in serialized_sme
    assert "raroc" not in serialized_sme

    # 2) SME0007 (DO_NOT_BORROW_STRUCTURAL): non-credit actions & zero approval violations
    rm_0007 = client.get("/api/v1/cases/SME0007/analyze?role=rm").json()
    pb_0007 = rm_0007["trace"]["next_step_playbook"]
    assert pb_0007["outcome"] == "DO_NOT_BORROW_STRUCTURAL"
    joined_0007 = " ".join(pb_0007["priority_actions_vi"] + pb_0007["fallback_options_vi"])
    assert "tạm dừng" in joined_0007.lower()
    assert not find_approval_violations(joined_0007)

    # 3) SME1338 (FINANCE + urgent): playbook present & chat stays verified with next-step line
    chat_1338 = client.post(
        "/api/v1/cases/SME1338/chat",
        json={
            "role": "rm",
            "persona": "credit_reviewer",
            "message": "Tư vấn phương án và bước tiếp theo cho SME1338",
        },
    ).json()
    assert chat_1338["guardrails"]["numbers_verified"] is True
    assert "Bước tiếp theo ưu tiên:" in chat_1338["reply"]

    # 4) NOT_ELIGIBLE: rejected_reasons_summary deduplicates reasons with zero approval promises
    live_0009 = _evaluate_case_live("SME0009")
    fake_rej = DecisionPackage(
        recommendation_type=RecommendationTypeEnum.NOT_ELIGIBLE,
        headline_vi="Chưa đạt điều kiện sản phẩm.",
        rationale_vi="Chưa thỏa tiêu chí Phụ lục A.",
        blended_plan=BlendedFacilityPlan(),
        rejected_products=[
            ProductOption(
                product_id="P-TEST-1",
                provider="VPBank",
                product_name="Test 1",
                eligible=False,
                recommended_limit_vnd=0,
                interest_rate_pct=0.0,
                disbursement_days=3,
                coverage_pct=0.0,
                rejection_reasons=["Thiếu tài sản bảo đảm cứng", "Chưa có hóa đơn điện tử"],
            ),
            ProductOption(
                product_id="P-TEST-2",
                provider="VPBank",
                product_name="Test 2",
                eligible=False,
                recommended_limit_vnd=0,
                interest_rate_pct=0.0,
                disbursement_days=3,
                coverage_pct=0.0,
                rejection_reasons=["Thiếu tài sản bảo đảm cứng"],
            ),
        ],
        repayment_source="Không áp dụng",
        use_of_funds_draft="Không áp dụng",
    )
    reasons = summarize_rejection_reasons(fake_rej)
    assert reasons == ["Thiếu tài sản bảo đảm cứng", "Chưa có hóa đơn điện tử"]
    pb_ne = build_next_step_playbook(
        sme_id="SME0009",
        role=RoleEnum.RM,
        pre_approval_sme=False,
        gov=store.build_governance("SME0009"),
        gap=live_0009["gap"],
        decision=fake_rej,
    )
    assert pb_ne["outcome"] == "NOT_ELIGIBLE"
    joined_ne = " ".join(pb_ne["priority_actions_vi"] + pb_ne["fallback_options_vi"])
    assert "phi tín dụng" in joined_ne.lower()
    assert not find_approval_violations(joined_ne)


def test_call_note_parses_natural_vietnamese_bill_extension() -> None:
    r1 = client.post(
        "/api/v1/cases/SME1338/call-note",
        json={
            "raw_note": "Khách báo gia hạn hóa đơn AP-SME1338-0037 thêm 15 ngày, SĐT 0912345678",
            "actor_id": "rm_01",
        },
    )
    assert r1.status_code == 200
    body1 = r1.json()
    assert "0912345678" not in body1["pii_masked_note"]
    assert body1["extracted_adjustments"]["bill_id"] == "AP-SME1338-0037"
    assert body1["extracted_adjustments"]["supplier_extension_days"] == 15

    r2 = client.post(
        "/api/v1/cases/SME1338/call-note",
        json={
            "raw_note": "Khach bao gia han hoa don AP-SME1338-0037 them 15 ngay",
            "actor_id": "rm_01",
        },
    )
    assert r2.status_code == 200
    body2 = r2.json()
    assert body2["extracted_adjustments"]["bill_id"] == "AP-SME1338-0037"
    assert body2["extracted_adjustments"]["supplier_extension_days"] == 15

    r3 = client.post(
        "/api/v1/cases/SME1338/call-note",
        json={
            "raw_note": "Khach bao cham 2 tuan",
            "actor_id": "rm_01",
        },
    )
    assert r3.status_code == 200
    body3 = r3.json()
    assert body3["extracted_adjustments"]["ar_delay_weeks"] == 2
