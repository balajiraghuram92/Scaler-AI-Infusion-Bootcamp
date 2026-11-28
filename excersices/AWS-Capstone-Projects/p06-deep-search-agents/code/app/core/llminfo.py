"""Model factory. The only place that knows the model provider. Reads the Azure settings when called and fails fast when one is missing."""
import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel

load_dotenv(override=True)


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def _build(model: str, max_tokens: int) -> BaseChatModel:
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    api_key = _env("AZURE_API_KEY")
    if not endpoint or not api_key or not model:
        raise ValueError(
            "LLM endpoint, API key or model name is missing: set AZURE_HAIKU_ENDPOINT, "
            "AZURE_API_KEY and AZURE_HAIKU_MODEL_NAME in .env (see .env.example)."
        )
    return ChatAnthropic(model=model, api_key=api_key, base_url=endpoint, max_tokens=max_tokens)


def get_llm(max_tokens: int = 600) -> BaseChatModel:
    """The strong model: planner and narrative (synthesis)."""
    return _build(_env("AZURE_HAIKU_MODEL_NAME"), max_tokens)


def get_small_llm(max_tokens: int = 600) -> BaseChatModel:
    """The small model: extraction and plan review (ADR-013). Uses AZURE_HAIKU_SMALL_MODEL_NAME when it is set; otherwise
    the strong model's name, so routing is off until a second deployment exists."""
    return _build(_env("AZURE_HAIKU_SMALL_MODEL_NAME") or _env("AZURE_HAIKU_MODEL_NAME"), max_tokens)
