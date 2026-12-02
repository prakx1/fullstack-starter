from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.llm import FakeLLMClient
from app.main import app
from app.metrics import metrics


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def _reset_metrics() -> None:
    metrics.reset()


@pytest.fixture
def fake_llm() -> FakeLLMClient:
    return FakeLLMClient()


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, fake_llm: FakeLLMClient) -> Iterator[TestClient]:
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    with TestClient(app) as c:
        app.state.llm = fake_llm  # swap in a fake we can inspect
        yield c
