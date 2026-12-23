"""Unit tests for Gemini-Primary + OpenAI-Fallback + Deterministic LLM Gateway."""

from __future__ import annotations

import sys
from types import SimpleNamespace

from src.agent.llm_gateway import LLMGateway, LLMGatewayConfig, LLMRequest, mask_pii


def test_gemini_primary_success(monkeypatch) -> None:
    captured_kwargs: dict = {}

    class FakeInteractions:
        def create(self, **kwargs):
            captured_kwargs.update(kwargs)
            return SimpleNamespace(output_text="Khuyến nghị sử dụng P-VPB-FACT.")

    class FakeClient:
        def __init__(self, api_key: str):
            self.api_key = api_key
            self.interactions = FakeInteractions()

    fake_genai_pkg = SimpleNamespace(Client=FakeClient)
    fake_google_pkg = SimpleNamespace(genai=fake_genai_pkg)
    monkeypatch.setitem(sys.modules, "google", fake_google_pkg)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai_pkg)

    openai_called = False

    def fake_openai(req: LLMRequest, prompt: str, system_inst: str) -> str:
        nonlocal openai_called
        openai_called = True
        return "should not be called"

    cfg = LLMGatewayConfig(
        gemini_api_key="test-gemini-key",
        gemini_model="gemini-3.5-flash-lite",
        openai_api_key="test-openai-key",
        max_retries=0,
    )
    gw = LLMGateway(config=cfg, openai_caller=fake_openai)
    resp = gw.generate(LLMRequest(prompt="Phân tích nhu cầu vốn lưu động SME0009."))

    assert resp.provider_used == "gemini"
    assert resp.model_used == "gemini-3.5-flash-lite"
    assert resp.fallback_triggered is False
    assert resp.fallback_reason is None
    assert openai_called is False
    assert captured_kwargs["store"] is False
    assert captured_kwargs["model"] == "gemini-3.5-flash-lite"


def test_fallback_to_openai_on_gemini_error() -> None:
    def failing_gemini(req: LLMRequest, prompt: str, system_inst: str) -> str:
        raise TimeoutError("429 rate limit exceeded")

    def working_openai(req: LLMRequest, prompt: str, system_inst: str) -> str:
        return "OpenAI fallback advisory response"

    cfg = LLMGatewayConfig(
        gemini_api_key="g-key",
        openai_api_key="o-key",
        openai_model="gpt-4o-mini",
        max_retries=0,
    )
    gw = LLMGateway(config=cfg, gemini_caller=failing_gemini, openai_caller=working_openai)
    resp = gw.generate(LLMRequest(prompt="So sánh phương án cho SME1091."))

    assert resp.provider_used == "openai"
    assert resp.model_used == "gpt-4o-mini"
    assert resp.fallback_triggered is True
    assert resp.fallback_reason is not None
    assert "TimeoutError" in resp.fallback_reason
    assert resp.content == "OpenAI fallback advisory response"


def test_fallback_to_openai_when_gemini_key_missing(monkeypatch) -> None:
    class FakeCompletions:
        def create(self, **kwargs):
            msg = SimpleNamespace(content="OpenAI key-only fallback")
            return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    class FakeOpenAI:
        def __init__(self, api_key: str, timeout: float):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))

    cfg = LLMGatewayConfig(
        gemini_api_key="",
        openai_api_key="valid-openai-key",
        max_retries=0,
    )
    gw = LLMGateway(config=cfg)
    resp = gw.generate(LLMRequest(prompt="Tư vấn dòng tiền cho SME0007."))

    assert resp.provider_used == "openai"
    assert resp.fallback_triggered is True
    assert resp.fallback_reason is not None
    assert "GEMINI_API_KEY is missing" in resp.fallback_reason
    assert resp.content == "OpenAI key-only fallback"


def test_deterministic_fallback_when_both_fail() -> None:
    def failing_gemini(req: LLMRequest, prompt: str, system_inst: str) -> str:
        raise RuntimeError("Gemini outage")

    def failing_openai(req: LLMRequest, prompt: str, system_inst: str) -> str:
        raise ConnectionError("OpenAI timeout")

    cfg = LLMGatewayConfig(gemini_api_key="g", openai_api_key="o", max_retries=0)
    gw = LLMGateway(config=cfg, gemini_caller=failing_gemini, openai_caller=failing_openai)
    resp = gw.generate(
        LLMRequest(
            prompt="Khuyến nghị cho SME0007",
            deterministic_fallback_text="Không nên vay vì biên gộp thấp hơn chi phí vận hành.",
        )
    )

    assert resp.provider_used == "deterministic_fallback"
    assert resp.fallback_triggered is True
    assert resp.fallback_reason is not None
    assert "Gemini failed" in resp.fallback_reason
    assert "OpenAI failed" in resp.fallback_reason
    assert "Không nên vay" in resp.content


def test_pii_masking_before_provider_call() -> None:
    seen_prompts: list[str] = []

    def failing_gemini(req: LLMRequest, prompt: str, system_inst: str) -> str:
        seen_prompts.append(prompt)
        raise RuntimeError("trigger fallback")

    def capturing_openai(req: LLMRequest, prompt: str, system_inst: str) -> str:
        seen_prompts.append(prompt)
        return "ok"

    raw_prompt = (
        "MST SYN0001254, STK 880123456789, email lak1782006@gmail.com, SDT 0983794606."
    )
    masked_preview, count = mask_pii(raw_prompt)
    assert count == 4
    assert "[MASKED_MST]" in masked_preview
    assert "[MASKED_ACC]" in masked_preview
    assert "[MASKED_EMAIL]" in masked_preview
    assert "[MASKED_PHONE]" in masked_preview

    gw = LLMGateway(
        config=LLMGatewayConfig(max_retries=0),
        gemini_caller=failing_gemini,
        openai_caller=capturing_openai,
    )
    resp = gw.generate(LLMRequest(prompt=raw_prompt))

    assert resp.pii_redactions == 4
    assert len(seen_prompts) == 2
    for sent in seen_prompts:
        assert "SYN0001254" not in sent
        assert "880123456789" not in sent
        assert "lak1782006@gmail.com" not in sent
        assert "0983794606" not in sent


def test_structured_json_parsing_gemini_and_openai() -> None:
    schema = {"type": "object", "properties": {"decision": {"type": "string"}}}

    # 1. Gemini returns malformed JSON -> triggers fallback to OpenAI returning valid JSON
    def bad_json_gemini(req: LLMRequest, prompt: str, system_inst: str) -> str:
        return "not-valid-json {"

    def valid_json_openai(req: LLMRequest, prompt: str, system_inst: str) -> str:
        return '{"decision": "khong_nen_vay_thieu_hut_co_cau"}'

    gw = LLMGateway(
        config=LLMGatewayConfig(max_retries=0),
        gemini_caller=bad_json_gemini,
        openai_caller=valid_json_openai,
    )
    resp_fallback = gw.generate(LLMRequest(prompt="Evaluate SME0007", json_schema=schema))
    assert resp_fallback.provider_used == "openai"
    assert resp_fallback.fallback_triggered is True
    assert resp_fallback.parsed_json == {"decision": "khong_nen_vay_thieu_hut_co_cau"}

    # 2. Gemini returns valid fenced JSON -> stays on Gemini
    def good_json_gemini(req: LLMRequest, prompt: str, system_inst: str) -> str:
        return '```json\n{"decision": "bao_thanh_toan"}\n```'

    gw_ok = LLMGateway(
        config=LLMGatewayConfig(max_retries=0),
        gemini_caller=good_json_gemini,
        openai_caller=valid_json_openai,
    )
    resp_ok = gw_ok.generate(LLMRequest(prompt="Evaluate SME1091", json_schema=schema))
    assert resp_ok.provider_used == "gemini"
    assert resp_ok.fallback_triggered is False
    assert resp_ok.parsed_json == {"decision": "bao_thanh_toan"}


def test_non_retryable_rate_limit_fails_fast() -> None:
    class RateLimitError(Exception):
        status_code = 429

    calls = 0

    def rate_limited_gemini(req: LLMRequest, prompt: str, system_inst: str) -> str:
        nonlocal calls
        calls += 1
        raise RateLimitError("429")

    def working_openai(req: LLMRequest, prompt: str, system_inst: str) -> str:
        return "openai ok"

    cfg = LLMGatewayConfig(
        gemini_api_key="g",
        openai_api_key="o",
        max_retries=2,
    )
    gw = LLMGateway(config=cfg, gemini_caller=rate_limited_gemini, openai_caller=working_openai)
    resp = gw.generate(LLMRequest(prompt="Test rate limit fast-fail"))

    assert calls == 1
    assert resp.provider_used == "openai"
    assert resp.fallback_triggered is True
