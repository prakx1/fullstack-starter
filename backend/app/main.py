"""FastAPI app: request IDs, structured access logs, metrics, error mapping."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse

from app import chat
from app.config import load_settings
from app.llm import (
    FakeLLMClient,
    LLMClient,
    LLMError,
    LLMOutputError,
    LLMUnavailableError,
    OpenAICompatibleClient,
)
from app.log import configure_logging, request_id_var
from app.metrics import metrics
from app.schemas import ChatRequest, ChatResponse

log = logging.getLogger("app")


def build_llm_client() -> LLMClient:
    settings = load_settings()
    if settings.use_fake_llm:
        log.warning("LLM_API_KEY not set: using the offline fake model")
        return FakeLLMClient()
    assert settings.llm_api_key is not None  # narrowed by use_fake_llm
    return OpenAICompatibleClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        timeout_s=settings.llm_timeout_s,
        max_retries=settings.llm_max_retries,
        max_output_tokens=settings.llm_max_output_tokens,
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging(load_settings().log_level)
    client = build_llm_client()
    app.state.llm = client
    yield
    if isinstance(client, OpenAICompatibleClient):
        await client.aclose()


app = FastAPI(title="GenAI starter", lifespan=lifespan)


@app.middleware("http")
async def request_context(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
    token = request_id_var.set(request_id)
    started = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["x-request-id"] = request_id
        return response
    finally:
        duration_ms = (time.perf_counter() - started) * 1000
        metrics.incr("http.requests")
        if status >= 500:
            metrics.incr("http.errors")
        metrics.observe_ms("http.latency", duration_ms)
        log.info(
            "request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": status,
                "duration_ms": round(duration_ms, 1),
            },
        )
        request_id_var.reset(token)


def get_llm(request: Request) -> LLMClient:
    client: LLMClient = request.app.state.llm
    return client


@app.exception_handler(LLMUnavailableError)
async def llm_unavailable(_: Request, exc: LLMUnavailableError) -> JSONResponse:
    log.error("llm unavailable", extra={"error": str(exc)})
    return JSONResponse(status_code=503, content={"detail": "Model temporarily unavailable"})


@app.exception_handler(LLMOutputError)
async def llm_bad_output(_: Request, exc: LLMOutputError) -> JSONResponse:
    log.error("llm output invalid", extra={"error": str(exc)})
    return JSONResponse(status_code=502, content={"detail": "Model returned an invalid response"})


@app.exception_handler(LLMError)
async def llm_error(_: Request, exc: LLMError) -> JSONResponse:
    log.error("llm error", extra={"error": str(exc)})
    return JSONResponse(status_code=502, content={"detail": "Model request failed"})


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/metrics")
async def get_metrics() -> dict[str, Any]:
    return metrics.snapshot()


@app.post("/api/chat", response_model=ChatResponse)
async def post_chat(body: ChatRequest, llm: LLMClient = Depends(get_llm)) -> ChatResponse:  # noqa: B008
    completion = await chat.answer(llm, body.message)
    return ChatResponse(
        reply=completion.text,
        model=completion.model,
        input_tokens=completion.input_tokens,
        output_tokens=completion.output_tokens,
        request_id=request_id_var.get(),
    )
