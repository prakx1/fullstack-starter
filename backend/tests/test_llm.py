from __future__ import annotations

import json

import httpx
import pytest
from pydantic import BaseModel

from app.llm import (
    FakeLLMClient,
    LLMError,
    LLMOutputError,
    LLMUnavailableError,
    Message,
    OpenAICompatibleClient,
    complete_structured,
)
from app.metrics import metrics

pytestmark = pytest.mark.anyio

OK_BODY = {
    "model": "test-model",
    "choices": [{"message": {"role": "assistant", "content": "hi there"}}],
    "usage": {"prompt_tokens": 12, "completion_tokens": 3},
}


def make_client(handler: httpx.MockTransport, max_retries: int = 2) -> OpenAICompatibleClient:
    return OpenAICompatibleClient(
        base_url="https://llm.test/v1",
        api_key="sk-test",
        model="test-model",
        max_retries=max_retries,
        transport=handler,
        backoff_base_s=0,  # no sleeping in tests
    )


async def test_success_parses_text_and_usage() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=OK_BODY)

    client = make_client(httpx.MockTransport(handler))
    out = await client.complete([Message(role="user", content="hello")])

    assert out.text == "hi there"
    assert (out.input_tokens, out.output_tokens) == (12, 3)
    assert seen[0].headers["authorization"] == "Bearer sk-test"
    assert json.loads(seen[0].content)["max_tokens"] == 512


async def test_retries_on_429_then_succeeds() -> None:
    responses = iter([httpx.Response(429), httpx.Response(503), httpx.Response(200, json=OK_BODY)])
    client = make_client(httpx.MockTransport(lambda _: next(responses)))

    out = await client.complete([Message(role="user", content="hello")])

    assert out.text == "hi there"
    assert metrics.snapshot()["counters"]["llm.retries"] == 2


async def test_retries_on_timeout_then_gives_up() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        raise httpx.ReadTimeout("slow", request=request)

    client = make_client(httpx.MockTransport(handler), max_retries=2)

    with pytest.raises(LLMUnavailableError):
        await client.complete([Message(role="user", content="hello")])
    assert attempts == 3


async def test_does_not_retry_client_errors() -> None:
    attempts = 0

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(400, json={"error": "bad request"})

    client = make_client(httpx.MockTransport(handler))

    with pytest.raises(LLMError):
        await client.complete([Message(role="user", content="hello")])
    assert attempts == 1


async def test_malformed_provider_response_raises_output_error() -> None:
    client = make_client(httpx.MockTransport(lambda _: httpx.Response(200, json={"oops": 1})))

    with pytest.raises(LLMOutputError):
        await client.complete([Message(role="user", content="hello")])


class Pick(BaseModel):
    title_id: str
    reason: str


async def test_structured_output_valid_first_time() -> None:
    fake = FakeLLMClient(responses=['{"title_id": "t1", "reason": "light comedy"}'])

    pick, _ = await complete_structured(fake, [Message(role="user", content="x")], Pick)

    assert pick == Pick(title_id="t1", reason="light comedy")
    assert len(fake.calls) == 1


async def test_structured_output_repairs_once_then_succeeds() -> None:
    fake = FakeLLMClient(responses=['{"title_id": "t1"}', '{"title_id": "t1", "reason": "fun"}'])

    pick, _ = await complete_structured(fake, [Message(role="user", content="x")], Pick)

    assert pick.reason == "fun"
    assert len(fake.calls) == 2
    assert "did not match the required JSON schema" in fake.calls[1][-1].content


async def test_structured_output_fails_after_second_bad_reply() -> None:
    fake = FakeLLMClient(responses=["not json", "still not json"])

    with pytest.raises(LLMOutputError):
        await complete_structured(fake, [Message(role="user", content="x")], Pick)
