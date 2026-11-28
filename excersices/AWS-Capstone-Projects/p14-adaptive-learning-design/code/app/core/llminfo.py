"""Provider-agnostic LLM helpers. Config is read from env names; missing config raises ValueError.

get_llm(prefix=...) builds the primary model from LLM_*, a backup from LLM_BACKUP_*, and the small
model from LLM_SMALL_MODEL (same provider and key as the primary). See docs/adr/ADR-005.
"""

import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI

load_dotenv()

PROVIDERS = ("anthropic", "openai")


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(max_tokens: int = 600, prefix: str = "LLM", model: str | None = None) -> BaseChatModel:
    provider = _env(f"{prefix}_PROVIDER").lower()
    base_url = _env(f"{prefix}_BASE_URL").rstrip("/")
    api_key = _env(f"{prefix}_API_KEY")
    model_name = model or _env(f"{prefix}_MODEL")
    if not provider or not base_url or not api_key or not model_name:
        raise ValueError(
            f"LLM config missing: set {prefix}_PROVIDER, {prefix}_BASE_URL, {prefix}_API_KEY "
            f"and {prefix}_MODEL in .env"
        )
    if provider == "anthropic":
        return ChatAnthropic(
            model=model_name,
            api_key=api_key,
            base_url=base_url.removesuffix("/v1/messages"),
            max_tokens=max_tokens,
        )
    if provider == "openai":
        return ChatOpenAI(model=model_name, api_key=api_key, base_url=base_url, max_tokens=max_tokens)
    raise ValueError(f"Unknown {prefix}_PROVIDER {provider!r}; use one of {PROVIDERS}")


async def enquire_llm(llm: BaseChatModel, prompt: str) -> AIMessage:
    """Single LLM call. Returns the full message so the caller can read usage_metadata."""
    return await llm.ainvoke(prompt)
