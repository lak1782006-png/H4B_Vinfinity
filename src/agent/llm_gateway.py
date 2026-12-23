"""Hybrid LLM Gateway: Gemini (Primary) -> OpenAI (Fallback) -> Deterministic Safety Net.

Implements Section 6.4 user protections:
- PII masking before any external LLM call (tax IDs, bank accounts, emails, phone numbers).
- Opt-out of server-side interaction storage on Gemini (`store=False`).
- Traceability (`trace_id`), latency telemetry, and graceful fallback on errors or missing keys.
"""

from __future__ import annotations

import json
import os
import re
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, Field

_PII_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bSYN\d+\b", re.IGNORECASE), "[MASKED_MST]"),
    (re.compile(r"\b880\d{6,}\b"), "[MASKED_ACC]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[MASKED_EMAIL]"),
    (re.compile(r"(?<!\d)(?:\+84|0)\d{9,10}(?!\d)"), "[MASKED_PHONE]"),
]


def mask_pii(text: str) -> tuple[str, int]:
    """Redact synthetic/real PII tokens before sending prompts to external LLM APIs."""
    if not text:
        return text, 0
    redactions = 0
    masked = text
    for pattern, replacement in _PII_PATTERNS:
        masked, count = pattern.subn(replacement, masked)
        redactions += count
    return masked, redactions


@dataclass
class LLMGatewayConfig:
    """Configuration for Gemini-Primary + OpenAI-Fallback LLM Gateway."""

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    timeout_seconds: float = 25.0
    max_retries: int = 1

    @classmethod
    def from_env(cls) -> LLMGatewayConfig:
        """Load gateway configuration from environment variables."""
        return cls(
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
            or "gemini-3.5-flash-lite",
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini",
            timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "25")),
            max_retries=max(0, int(os.getenv("LLM_MAX_RETRIES", "1"))),
        )


class LLMRequest(BaseModel):
    """Normalized request passed into the LLM Gateway."""

    prompt: str
    system_instruction: str = (
        "You are an AI Working Capital Financing adviser. Never fabricate numbers, "
        "never state or imply that a loan is approved, and base every claim on verified data."
    )
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    max_output_tokens: int = Field(default=1200, ge=64, le=8192)
    json_schema: dict[str, Any] | None = None
    deterministic_fallback_text: str | None = None
    mask_sensitive_data: bool = True


class LLMResponse(BaseModel):
    """Normalized response returned by the LLM Gateway with provenance metadata."""

    content: str
    parsed_json: dict[str, Any] | None = None
    provider_used: Literal["gemini", "openai", "deterministic_fallback"]
    model_used: str
    fallback_triggered: bool = False
    fallback_reason: str | None = None
    pii_redactions: int = 0
    latency_ms: int = 0
    trace_id: str


ProviderCaller = Callable[[LLMRequest, str, str], str]


def _is_non_retryable_error(exc: Exception) -> bool:
    """Return True for HTTP/provider errors where immediate fallback is better than retrying."""
    if getattr(exc, "status_code", None) in (400, 401, 403, 404, 429):
        return True
    return type(exc).__name__ in (
        "RateLimitError",
        "AuthenticationError",
        "PermissionDeniedError",
        "NotFoundError",
        "BadRequestError",
    )


def _parse_json_object(raw_text: str) -> dict[str, Any]:
    """Parse and validate that the model returned a JSON object."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise TypeError("Expected JSON object at top level.")
    return parsed


class LLMGateway:
    """Three-tier resilient LLM gateway: Gemini -> OpenAI -> Deterministic Safety Net."""

    def __init__(
        self,
        config: LLMGatewayConfig | None = None,
        gemini_caller: ProviderCaller | None = None,
        openai_caller: ProviderCaller | None = None,
    ) -> None:
        self.config = config or LLMGatewayConfig.from_env()
        self._gemini_caller = gemini_caller
        self._openai_caller = openai_caller

    def _default_gemini_call(
        self, req: LLMRequest, masked_prompt: str, masked_system: str
    ) -> str:
        if not self.config.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is missing.")

        from google import genai

        try:
            from google.genai import types

            http_opts = types.HttpOptions(
                timeout=int(self.config.timeout_seconds * 1000),
                retry_options=types.HttpRetryOptions(attempts=1),
            )
            client = genai.Client(api_key=self.config.gemini_api_key, http_options=http_opts)
        except (ImportError, AttributeError, TypeError):
            client = genai.Client(api_key=self.config.gemini_api_key)
        kwargs: dict[str, Any] = {
            "model": self.config.gemini_model,
            "input": masked_prompt,
            "system_instruction": masked_system,
            "generation_config": {
                "temperature": req.temperature,
                "max_output_tokens": req.max_output_tokens,
            },
            "store": False,
            "timeout": self.config.timeout_seconds,
        }
        if req.json_schema is not None:
            kwargs["response_format"] = req.json_schema
            kwargs["response_mime_type"] = "application/json"

        interaction = client.interactions.create(**kwargs)
        text = getattr(interaction, "output_text", None)
        if not text or not str(text).strip():
            raise RuntimeError("Gemini returned empty output_text.")
        return str(text)

    def _default_openai_call(
        self, req: LLMRequest, masked_prompt: str, masked_system: str
    ) -> str:
        if not self.config.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is missing.")

        from openai import OpenAI

        try:
            client = OpenAI(
                api_key=self.config.openai_api_key,
                timeout=self.config.timeout_seconds,
                max_retries=0,
            )
        except TypeError:
            client = OpenAI(
                api_key=self.config.openai_api_key,
                timeout=self.config.timeout_seconds,
            )
        system_msg = masked_system
        kwargs: dict[str, Any] = {
            "model": self.config.openai_model,
            "temperature": req.temperature,
            "max_tokens": req.max_output_tokens,
        }
        if req.json_schema is not None:
            schema_str = json.dumps(req.json_schema, ensure_ascii=False)
            system_msg = (
                f"{masked_system}\n\n"
                "Return ONLY a valid JSON object matching this schema:\n"
                f"{schema_str}"
            )
            kwargs["response_format"] = {"type": "json_object"}

        kwargs["messages"] = [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": masked_prompt},
        ]
        completion = client.chat.completions.create(**kwargs)
        content = completion.choices[0].message.content if completion.choices else None
        if not content or not str(content).strip():
            raise RuntimeError("OpenAI returned empty completion content.")
        return str(content)

    def _run_with_retries(
        self,
        caller: ProviderCaller,
        req: LLMRequest,
        masked_prompt: str,
        masked_system: str,
    ) -> tuple[str, dict[str, Any] | None]:
        last_exc: Exception | None = None
        attempts = 1 + max(0, self.config.max_retries)
        for attempt in range(attempts):
            try:
                raw_text = caller(req, masked_prompt, masked_system)
                parsed = _parse_json_object(raw_text) if req.json_schema is not None else None
                return raw_text, parsed
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                if _is_non_retryable_error(exc):
                    break
                if attempt + 1 < attempts:
                    time.sleep(0.25 * (attempt + 1))
        assert last_exc is not None
        raise last_exc

    def generate(self, req: LLMRequest) -> LLMResponse:
        """Execute LLM request via Gemini primary, falling back to OpenAI then deterministic."""
        started = time.perf_counter()
        trace_id = uuid.uuid4().hex[:12]

        if req.mask_sensitive_data:
            masked_prompt, prompt_redactions = mask_pii(req.prompt)
            masked_system, sys_redactions = mask_pii(req.system_instruction)
            total_redactions = prompt_redactions + sys_redactions
        else:
            masked_prompt = req.prompt
            masked_system = req.system_instruction
            total_redactions = 0

        gemini_fn = self._gemini_caller or self._default_gemini_call
        openai_fn = self._openai_caller or self._default_openai_call

        gemini_error: str | None = None
        try:
            content, parsed = self._run_with_retries(
                gemini_fn, req, masked_prompt, masked_system
            )
            return LLMResponse(
                content=content,
                parsed_json=parsed,
                provider_used="gemini",
                model_used=self.config.gemini_model,
                fallback_triggered=False,
                fallback_reason=None,
                pii_redactions=total_redactions,
                latency_ms=int((time.perf_counter() - started) * 1000),
                trace_id=trace_id,
            )
        except Exception as exc:  # noqa: BLE001
            gemini_error = f"Gemini failed ({type(exc).__name__}: {exc})"

        openai_error: str | None = None
        try:
            content, parsed = self._run_with_retries(
                openai_fn, req, masked_prompt, masked_system
            )
            return LLMResponse(
                content=content,
                parsed_json=parsed,
                provider_used="openai",
                model_used=self.config.openai_model,
                fallback_triggered=True,
                fallback_reason=gemini_error,
                pii_redactions=total_redactions,
                latency_ms=int((time.perf_counter() - started) * 1000),
                trace_id=trace_id,
            )
        except Exception as exc:  # noqa: BLE001
            openai_error = f"OpenAI failed ({type(exc).__name__}: {exc})"

        combined_reason = f"{gemini_error}; {openai_error}"
        fallback_content = req.deterministic_fallback_text
        fallback_parsed: dict[str, Any] | None = None
        if not fallback_content:
            if req.json_schema is not None:
                fallback_parsed = {
                    "status": "deterministic_fallback",
                    "message": (
                        "Khuyến nghị được tạo từ tầng tính toán định danh nội bộ "
                        "do kết nối LLM tạm thời gián đoạn. Kết quả không phải phê duyệt vay."
                    ),
                    "trace_id": trace_id,
                }
                fallback_content = json.dumps(fallback_parsed, ensure_ascii=False)
            else:
                fallback_content = (
                    "Hệ thống LLM đang tạm thời gián đoạn; vui lòng tham khảo bảng số liệu "
                    "định lượng đã kiểm chứng từ Core Engine (cần RM phê duyệt trước khi gửi khách hàng)."
                )
        elif req.json_schema is not None:
            try:
                fallback_parsed = _parse_json_object(fallback_content)
            except Exception:  # noqa: BLE001
                fallback_parsed = None

        return LLMResponse(
            content=fallback_content,
            parsed_json=fallback_parsed,
            provider_used="deterministic_fallback",
            model_used="deterministic-core-v1",
            fallback_triggered=True,
            fallback_reason=combined_reason,
            pii_redactions=total_redactions,
            latency_ms=int((time.perf_counter() - started) * 1000),
            trace_id=trace_id,
        )
