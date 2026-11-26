"""Provider-agnostic LLM helpers. Config is read from env names; missing config raises ValueError."""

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


def get_llm(max_tokens: int = 600) -> BaseChatModel:
    provider = _env("LLM_PROVIDER").lower()
    base_url = _env("LLM_BASE_URL").rstrip("/")
    api_key = _env("LLM_API_KEY")
    model = _env("LLM_MODEL")
    if not provider or not base_url or not api_key or not model:
        raise ValueError(
            "LLM config missing: set LLM_PROVIDER, LLM_BASE_URL, LLM_API_KEY and LLM_MODEL in .env"
        )
    if provider == "anthropic":
        return ChatAnthropic(
            model=model,
            api_key=api_key,
            base_url=base_url.removesuffix("/v1/messages"),
            max_tokens=max_tokens,
        )
    if provider == "openai":
        return ChatOpenAI(model=model, api_key=api_key, base_url=base_url, max_tokens=max_tokens)
    raise ValueError(f"Unknown LLM_PROVIDER {provider!r}; use one of {PROVIDERS}")


async def enquire_llm(llm: BaseChatModel, prompt: str) -> AIMessage:
    """Single LLM call. Returns the full message so the caller can read usage_metadata."""
    return await llm.ainvoke(prompt)
