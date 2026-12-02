"""Settings from environment variables. Nothing secret is hard-coded."""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    llm_base_url: str
    llm_api_key: str | None
    llm_model: str
    llm_timeout_s: float
    llm_max_retries: int
    llm_max_output_tokens: int
    log_level: str

    @property
    def use_fake_llm(self) -> bool:
        """No API key means we run fully offline with a deterministic fake model."""
        return not self.llm_api_key


def load_settings() -> Settings:
    settings = Settings(
        # Any OpenAI-compatible Chat Completions endpoint works (OpenAI, Azure, vLLM, LiteLLM, ...).
        llm_base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
        llm_api_key=os.getenv("LLM_API_KEY") or None,
        llm_model=os.getenv("LLM_MODEL", ""),
        llm_timeout_s=float(os.getenv("LLM_TIMEOUT_S", "20")),
        llm_max_retries=int(os.getenv("LLM_MAX_RETRIES", "2")),
        llm_max_output_tokens=int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "512")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )
    if not settings.use_fake_llm and not settings.llm_model:
        raise ConfigError("LLM_API_KEY is set but LLM_MODEL is empty; set LLM_MODEL in .env")
    return settings
