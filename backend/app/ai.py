"""Provider boundary for FS06. Keys stay server-side and inputs are masked first."""

import asyncio
import json
import logging
import os
import re
import time
from collections.abc import AsyncIterator, Callable, Iterator
from dataclasses import dataclass

from pydantic import ValidationError

from app.config import prompt_text
from app.schemas import TriageSuggestion


LOGGER = logging.getLogger("fs06.ai")
PROMPT_VERSION = "triage-v1"
EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{6,}\d)(?!\w)")


@dataclass(frozen=True)
class TriageOutcome:
    suggestion: TriageSuggestion
    provider: str
    mode: str
    model: str | None
    input_tokens: int | None
    output_tokens: int | None
    latency_ms: int
    fallback_used: bool
    fallback_reason: str | None
    structured_output_valid: bool | None


def mask_pii(text: str) -> str:
    """Mask the email addresses and phone-number patterns required by FS06."""
    return PHONE_RE.sub("[PHONE]", EMAIL_RE.sub("[EMAIL]", text))


def _fallback_suggestion(title: str, description: str) -> TriageSuggestion:
    text = _triage_text(title, description)
    return TriageSuggestion(
        category=_fallback_category(text),
        priority=_fallback_priority(text),
        suggested_reply="Thanks for reporting this. We have recorded the issue and will review it. Please add any relevant troubleshooting steps if available.",
    )


def _triage_text(title: str, description: str) -> str:
    return f"{title} {description}".casefold()


def _fallback_category(text: str) -> str:
    if any(word in text for word in ("password", "permission", "access", "locked out", "login")):
        category = "access"
    elif any(word in text for word in ("account", "profile", "email account", "mailbox")):
        category = "account"
    elif any(word in text for word in ("wifi", "wi-fi", "network", "vpn", "internet", "connection")):
        category = "network"
    elif any(word in text for word in ("app", "application", "software", "install", "crash", "browser")):
        category = "software"
    elif any(word in text for word in ("laptop", "screen", "keyboard", "monitor", "mouse", "printer", "hardware")):
        category = "hardware"
    else:
        category = "other"

    return category


def _fallback_priority(text: str) -> str:
    if any(word in text for word in ("urgent", "cannot work", "can't work", "business stopped", "all users")):
        priority = "urgent"
    elif any(word in text for word in ("blocked", "unable", "not working", "work stopped")):
        priority = "high"
    elif any(word in text for word in ("minor", "when convenient", "cosmetic")):
        priority = "low"
    else:
        priority = "normal"

    return priority


def _serialize_triage_input(title: str, description: str) -> str:
    """Serialize ticket fields that have already been masked."""
    return json.dumps({"title": title, "description": description}, ensure_ascii=False)


def _provider_settings() -> tuple[str, str | None, str | None, float]:
    provider = os.getenv("AI_PROVIDER", "mock").strip().lower()
    if provider not in {"mock", "openai", "anthropic"}:
        provider = "unsupported"
    if provider == "openai":
        key, model = os.getenv("OPENAI_API_KEY", "").strip(), os.getenv("OPENAI_MODEL", "").strip()
    elif provider == "anthropic":
        key, model = os.getenv("ANTHROPIC_API_KEY", "").strip(), os.getenv("ANTHROPIC_MODEL", "").strip()
    else:
        key, model = None, None
    try:
        timeout = float(os.getenv("AI_REQUEST_TIMEOUT_SECONDS", "12"))
    except ValueError:
        timeout = 12.0
    return provider, key or None, model or None, min(max(timeout, 1.0), 60.0)


def _retryable(exc: Exception) -> bool:
    status_code = getattr(exc, "status_code", None)
    return (
        status_code == 429
        or (isinstance(status_code, int) and status_code >= 500)
        or any(word in type(exc).__name__.lower() for word in ("timeout", "connection", "network"))
    )


def _openai_triage(title: str, description: str, api_key: str, model: str, timeout: float):
    from openai import OpenAI

    client = OpenAI(api_key=api_key, timeout=timeout, max_retries=0)
    response = client.responses.parse(
        model=model,
        instructions=prompt_text("triage_v1.txt"),
        input=_serialize_triage_input(title, description),
        text_format=TriageSuggestion,
        max_output_tokens=350,
    )
    if response.output_parsed is None:
        raise ValueError("The provider returned no schema-validated triage result.")
    suggestion = TriageSuggestion.model_validate(response.output_parsed)
    usage = response.usage
    return suggestion, getattr(usage, "input_tokens", None), getattr(usage, "output_tokens", None)


def _anthropic_triage(title: str, description: str, api_key: str, model: str, timeout: float):
    from anthropic import Anthropic

    client = Anthropic(api_key=api_key, timeout=timeout, max_retries=0)
    response = client.messages.create(
        model=model,
        max_tokens=350,
        system=prompt_text("triage_v1.txt"),
        messages=[{"role": "user", "content": _serialize_triage_input(title, description)}],
        tools=[{
            "name": "return_ticket_triage",
            "description": "Return the category, priority, and concise suggested reply for this ticket.",
            "input_schema": TriageSuggestion.model_json_schema(),
            "strict": True,
        }],
        tool_choice={"type": "tool", "name": "return_ticket_triage"},
    )
    block = next((item for item in response.content if getattr(item, "type", None) == "tool_use"), None)
    if block is None:
        raise ValueError("The provider returned no structured triage tool result.")
    suggestion = TriageSuggestion.model_validate(block.input)
    usage = response.usage
    return suggestion, getattr(usage, "input_tokens", None), getattr(usage, "output_tokens", None)


def stream_chat_sync(message: str) -> Iterator[str]:
    """Synchronous SDK streaming example used by the FS06 terminal exercise."""
    provider, api_key, model, timeout = _provider_settings()
    if provider not in {"mock", "openai", "anthropic"}:
        yield "The configured AI provider is unsupported. Please continue with manual triage."
        return
    if provider == "mock" or not api_key or not model:
        text = "Demo response: synchronous streaming is connected; configure a provider for live output."
        for start in range(0, len(text), 16):
            yield text[start : start + 16]
        return
    try:
        if provider == "openai":
            from openai import OpenAI

            client = OpenAI(api_key=api_key, timeout=timeout, max_retries=0)
            with client.responses.stream(
                model=model,
                instructions=prompt_text("chat_v1.txt"),
                input=mask_pii(message),
                max_output_tokens=500,
            ) as stream:
                for event in stream:
                    if event.type == "response.output_text.delta":
                        yield event.delta
            return
        if provider == "anthropic":
            from anthropic import Anthropic

            client = Anthropic(api_key=api_key, timeout=timeout, max_retries=0)
            with client.messages.stream(
                model=model,
                max_tokens=500,
                system=prompt_text("chat_v1.txt"),
                messages=[{"role": "user", "content": mask_pii(message)}],
            ) as stream:
                for text in stream.text_stream:
                    yield text
            return
        yield "This AI provider is not supported. Continue with manual triage."
    except Exception as exc:
        LOGGER.warning("FS06 sync chat stream failed provider=%s error_type=%s", provider, type(exc).__name__)
        yield "The live assistant is unavailable. Please continue with manual triage."


def generate_triage(title: str, description: str) -> TriageOutcome:
    started = time.perf_counter()
    masked_title, masked_description = mask_pii(title), mask_pii(description)
    provider, api_key, model, timeout = _provider_settings()
    if provider == "mock":
        return TriageOutcome(_fallback_suggestion(masked_title, masked_description), "mock", "mock", None, None, None,
                             round((time.perf_counter() - started) * 1000), False, None, None)

    if provider not in {"openai", "anthropic"}:
        reason = "unsupported_provider"
    elif not api_key:
        reason = "missing_api_key"
    elif not model:
        reason = "missing_model"
    else:
        operation: Callable = _openai_triage if provider == "openai" else _anthropic_triage
        for attempt in range(2):
            try:
                suggestion, input_tokens, output_tokens = operation(masked_title, masked_description, api_key, model, timeout)
                suggestion = suggestion.model_copy(update={"suggested_reply": mask_pii(suggestion.suggested_reply)})
                return TriageOutcome(suggestion, provider, "live", model, input_tokens, output_tokens,
                                     round((time.perf_counter() - started) * 1000), False, None, True)
            except (ValidationError, ValueError) as exc:
                if attempt == 0:
                    time.sleep(0.2)
                    continue
                reason = "invalid_structured_output"
                LOGGER.warning("FS06 triage fallback provider=%s reason=%s", provider, type(exc).__name__)
                break
            except Exception as exc:  # Provider SDK failures must degrade to manual triage, not crash ticket intake.
                if attempt == 0 and _retryable(exc):
                    time.sleep(0.2)
                    continue
                status_code = getattr(exc, "status_code", None)
                reason = "rate_limited" if status_code == 429 else "provider_timeout" if _retryable(exc) else "provider_error"
                LOGGER.warning("FS06 triage fallback provider=%s reason=%s error_type=%s", provider, reason, type(exc).__name__)
                break

    return TriageOutcome(_fallback_suggestion(masked_title, masked_description), provider, "fallback", model, None, None,
                         round((time.perf_counter() - started) * 1000), True, reason,
                         False if reason == "invalid_structured_output" else None)


async def _openai_stream(message: str, api_key: str, model: str, timeout: float) -> AsyncIterator[str]:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=api_key, timeout=timeout, max_retries=0)
    async with client.responses.stream(
        model=model,
        instructions=prompt_text("chat_v1.txt"),
        input=mask_pii(message),
        max_output_tokens=500,
    ) as stream:
        async for event in stream:
            if event.type == "response.output_text.delta":
                yield event.delta


async def _anthropic_stream(message: str, api_key: str, model: str, timeout: float) -> AsyncIterator[str]:
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic(api_key=api_key, timeout=timeout, max_retries=0)
    async with client.messages.stream(
        model=model,
        max_tokens=500,
        system=prompt_text("chat_v1.txt"),
        messages=[{"role": "user", "content": mask_pii(message)}],
    ) as stream:
        async for text in stream.text_stream:
            yield text


async def stream_chat(message: str) -> AsyncIterator[str]:
    provider, api_key, model, timeout = _provider_settings()
    if provider not in {"mock", "openai", "anthropic"}:
        yield "The configured AI provider is unsupported. Please continue with manual triage."
        return
    if provider == "mock" or not api_key or not model:
        text = "Demo response: the streaming endpoint is connected. Add a provider key and model in backend/.env to receive a live model response."
        for start in range(0, len(text), 16):
            yield text[start : start + 16]
            await asyncio.sleep(0.025)
        return
    sent = False
    try:
        stream = _openai_stream(mask_pii(message), api_key, model, timeout) if provider == "openai" else _anthropic_stream(mask_pii(message), api_key, model, timeout)
        async for chunk in stream:
            sent = True
            yield chunk
    except Exception as exc:
        LOGGER.warning("FS06 chat stream failed provider=%s error_type=%s", provider, type(exc).__name__)
        message = "The live assistant is unavailable. Please continue with manual triage."
        if not sent:
            for start in range(0, len(message), 16):
                yield message[start : start + 16]
                await asyncio.sleep(0.025)
        else:
            yield "\nThe stream was interrupted; please retry or continue manually."
