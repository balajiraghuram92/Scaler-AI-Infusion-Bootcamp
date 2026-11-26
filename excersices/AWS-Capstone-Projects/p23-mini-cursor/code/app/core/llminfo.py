"""Provider-agnostic chat model factory. Reads environment variables only and fails fast when config is missing."""

from __future__ import annotations

import os

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI

PROVIDERS = ("anthropic", "openai_compatible")


def _require(name: str) -> str:
    value = (os.getenv(name) or "").strip()
    if not value:
        raise ValueError(f"{name} is missing or empty; set it in .env (see .env.example)")
    return value


def get_llm(max_tokens: int = 1024) -> BaseChatModel:
    """Build the chat model named by MINI_CURSOR_LLM_PROVIDER. No network call is made here."""
    provider = _require("MINI_CURSOR_LLM_PROVIDER")
    if provider not in PROVIDERS:
        raise ValueError(f"MINI_CURSOR_LLM_PROVIDER must be one of {PROVIDERS}; got {provider!r}")
    model = _require("MINI_CURSOR_LLM_MODEL")
    base_url = _require("MINI_CURSOR_LLM_BASE_URL")
    api_key = _require("MINI_CURSOR_LLM_API_KEY")
    if provider == "anthropic":
        return ChatAnthropic(model=model, api_key=api_key, base_url=base_url, max_tokens=max_tokens, temperature=0)
    return ChatOpenAI(model=model, api_key=api_key, base_url=base_url, max_tokens=max_tokens, temperature=0)
