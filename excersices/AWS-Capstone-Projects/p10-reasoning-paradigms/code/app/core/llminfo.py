"""Provider-agnostic LLM helper. Config comes from env vars; missing config fails fast with ValueError."""

import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic

DEFAULT_MAX_TOKENS = 500
DEFAULT_TEMPERATURE = 0.0  # None omits the setting, for models that reject it (site 6.2 and 6.3 note)


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(max_tokens: int = DEFAULT_MAX_TOKENS, temperature: float | None = DEFAULT_TEMPERATURE) -> ChatAnthropic:
    """Build the chat model. It makes no network call until it is invoked."""
    if max_tokens <= 0:
        raise ValueError("max_tokens must be a positive integer")
    if temperature is not None and not 0.0 <= temperature <= 1.0:
        raise ValueError("temperature must be between 0.0 and 1.0, or None to leave it out")
    load_dotenv()  # reads code/.env if present; never overrides variables already set
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    model_name = _env("AZURE_HAIKU_MODEL_NAME")
    api_key = _env("AZURE_API_KEY")
    if not endpoint or not model_name or not api_key:
        raise ValueError(
            "LLM endpoint, model name or API key is missing. Set AZURE_HAIKU_ENDPOINT, "
            "AZURE_HAIKU_MODEL_NAME and AZURE_API_KEY (see .env.example)."
        )
    settings: dict[str, object] = {
        "model": model_name,
        "api_key": api_key,
        "base_url": endpoint,
        "max_tokens": max_tokens,
    }
    if temperature is not None:
        settings["temperature"] = temperature
    return ChatAnthropic(**settings)  # type: ignore[arg-type]
