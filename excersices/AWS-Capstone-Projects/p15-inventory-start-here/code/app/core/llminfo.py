"""Provider-agnostic LLM helpers. The model is Claude Haiku on Azure AI Foundry, called through ChatAnthropic.

Same env names as Trip Buddy's core/llminfo.py. If config is missing we raise ValueError (fail fast),
never return a canned answer.
"""

from __future__ import annotations

import os

from langchain_anthropic import ChatAnthropic

from app.core.config import load_env

REQUEST_TIMEOUT_SECONDS = 45.0  # the course's timeout=45
MAX_RETRIES = 2  # the course's max_retries=2
TEMPERATURE = 0  # the same question gets nearly the same answer. Good for business numbers


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(max_tokens: int = 500) -> ChatAnthropic:
    load_env()
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    model = _env("AZURE_HAIKU_MODEL_NAME")
    api_key = _env("AZURE_API_KEY")
    if not endpoint or not model or not api_key:
        raise ValueError(
            "LLM config is missing: set AZURE_HAIKU_ENDPOINT, AZURE_HAIKU_MODEL_NAME and AZURE_API_KEY in .env."
        )
    # Field names, not aliases: the aliases (api_key, base_url, timeout) differ across langchain-anthropic versions.
    return ChatAnthropic(
        model=model,
        anthropic_api_key=api_key,
        anthropic_api_url=endpoint,
        max_tokens=max_tokens,
        temperature=TEMPERATURE,
        default_request_timeout=REQUEST_TIMEOUT_SECONDS,
        max_retries=MAX_RETRIES,
    )


def enquire_llm(prompt: str, max_tokens: int = 250) -> str:
    return str(get_llm(max_tokens=max_tokens).invoke(prompt).content).strip()
