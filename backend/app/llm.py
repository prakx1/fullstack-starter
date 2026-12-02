"""LLM client: one place for timeouts, retries, token accounting and output validation.

Every model call in the app goes through `LLMClient`. Swap providers or add a gateway
here without touching business logic.
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
import re
import time
from dataclasses import dataclass
from typing import Any, Literal, Protocol, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.metrics import metrics

log = logging.getLogger("app.llm")

Role = Literal["system", "user", "assistant"]
T = TypeVar("T", bound=BaseModel)

RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504}


@dataclass(frozen=True)
class Message:
    role: Role
    content: str


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: float


class LLMError(RuntimeError):
    """Base error for model calls."""


class LLMUnavailableError(LLMError):
    """The provider failed after all retries (timeouts, 5xx, rate limits)."""


class LLMOutputError(LLMError):
    """The model answered, but not in the shape we asked for."""


class LLMClient(Protocol):
    async def complete(
        self,
        messages: list[Message],
        *,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> Completion: ...


class OpenAICompatibleClient:
    """Chat Completions over HTTP with timeout, bounded retries, backoff + jitter."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout_s: float = 20.0,
        max_retries: int = 2,
        max_output_tokens: int = 512,
        transport: httpx.AsyncBaseTransport | None = None,
        backoff_base_s: float = 0.5,
    ) -> None:
        self._model = model
        self._max_retries = max_retries
        self._max_output_tokens = max_output_tokens
        self._backoff_base_s = backoff_base_s
        self._http = httpx.AsyncClient(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=httpx.Timeout(timeout_s),
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._http.aclose()

    async def complete(
        self,
        messages: list[Message],
        *,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> Completion:
        body: dict[str, Any] = {
            "model": self._model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "max_tokens": max_tokens or self._max_output_tokens,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}

        last_error: str = "unknown"
        for attempt in range(self._max_retries + 1):
            started = time.perf_counter()
            try:
                resp = await self._http.post("/chat/completions", json=body)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = f"{type(exc).__name__}: {exc}"
            else:
                if resp.status_code < 400:
                    return self._parse(resp, started)
                last_error = f"HTTP {resp.status_code}"
                if resp.status_code not in RETRYABLE_STATUS:
                    metrics.incr("llm.errors")
                    raise LLMError(f"Non-retryable provider error: {last_error}")

            metrics.incr("llm.retries")
            log.warning(
                "llm call failed",
                extra={
                    "attempt": attempt + 1,
                    "error": last_error,
                    "gen_ai.request.model": self._model,
                },
            )
            if attempt < self._max_retries:
                # Exponential backoff with full jitter avoids synchronized retry storms.
                await asyncio.sleep(random.uniform(0, self._backoff_base_s * 2**attempt))  # noqa: S311

        metrics.incr("llm.errors")
        raise LLMUnavailableError(
            f"LLM unavailable after {self._max_retries + 1} attempts: {last_error}"
        )

    def _parse(self, resp: httpx.Response, started: float) -> Completion:
        latency_ms = (time.perf_counter() - started) * 1000
        try:
            data = resp.json()
            text = data["choices"][0]["message"]["content"] or ""
            usage = data.get("usage") or {}
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            metrics.incr("llm.errors")
            raise LLMOutputError(f"Unexpected provider response shape: {exc}") from exc

        completion = Completion(
            text=text,
            model=str(data.get("model", self._model)),
            input_tokens=int(usage.get("prompt_tokens", 0)),
            output_tokens=int(usage.get("completion_tokens", 0)),
            latency_ms=latency_ms,
        )
        _record(completion)
        return completion


class FakeLLMClient:
    """Deterministic offline model for tests, evals and demos without an API key.

    `responses` lets a test script exact outputs in order; otherwise it echoes the last
    user message so the full stack can be exercised end to end.
    """

    def __init__(self, responses: list[str] | None = None, model: str = "fake-llm") -> None:
        self._responses = list(responses or [])
        self._model = model
        self.calls: list[list[Message]] = []

    async def complete(
        self,
        messages: list[Message],
        *,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> Completion:
        self.calls.append(messages)
        if self._responses:
            text = self._responses.pop(0)
        else:
            last_user = next((m.content for m in reversed(messages) if m.role == "user"), "")
            last_user = re.sub(r"</?user_input>", "", last_user)
            text = (
                json.dumps({"echo": last_user})
                if json_mode
                else f"(fake model) You said: {last_user}"
            )
        completion = Completion(
            text=text,
            model=self._model,
            input_tokens=sum(len(m.content.split()) for m in messages),
            output_tokens=len(text.split()),
            latency_ms=0.0,
        )
        _record(completion)
        return completion


async def complete_structured(
    client: LLMClient,
    messages: list[Message],
    schema: type[T],
    *,
    max_tokens: int | None = None,
) -> tuple[T, Completion]:
    """Ask for JSON, validate it against `schema`, and retry once with the validation error.

    Never trust free-form model output at a boundary: parse it or fail loudly.
    """
    completion = await client.complete(messages, max_tokens=max_tokens, json_mode=True)
    try:
        return schema.model_validate_json(completion.text), completion
    except ValidationError as first_error:
        log.warning(
            "llm output failed validation, retrying once", extra={"error": str(first_error)}
        )
        metrics.incr("llm.validation_retries")
        repair = [
            *messages,
            Message(role="assistant", content=completion.text),
            Message(
                role="user",
                content=(
                    "Your previous reply did not match the required JSON schema. "
                    f"Errors: {first_error.errors(include_url=False)}. "
                    "Reply again with only valid JSON."
                ),
            ),
        ]
        completion = await client.complete(repair, max_tokens=max_tokens, json_mode=True)
        try:
            return schema.model_validate_json(completion.text), completion
        except ValidationError as exc:
            metrics.incr("llm.validation_failures")
            raise LLMOutputError(f"Model output failed schema validation twice: {exc}") from exc


def _record(c: Completion) -> None:
    metrics.incr("llm.calls")
    metrics.incr("llm.input_tokens", c.input_tokens)
    metrics.incr("llm.output_tokens", c.output_tokens)
    metrics.observe_ms("llm.latency", c.latency_ms)
    # Attribute names follow OpenTelemetry GenAI semantic conventions (gen_ai.*).
    log.info(
        "llm call ok",
        extra={
            "gen_ai.response.model": c.model,
            "gen_ai.usage.input_tokens": c.input_tokens,
            "gen_ai.usage.output_tokens": c.output_tokens,
            "latency_ms": round(c.latency_ms, 1),
        },
    )
