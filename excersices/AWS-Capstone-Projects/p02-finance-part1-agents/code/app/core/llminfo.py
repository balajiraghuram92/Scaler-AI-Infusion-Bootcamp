"""Provider-agnostic LLM factory. Fails fast when configuration is missing."""

from langchain_anthropic import ChatAnthropic

from app.core.config import env

DEFAULT_TIMEOUT_SECONDS = 60.0  # per request; LLM_TIMEOUT_SECONDS overrides it (27 Nov open-items pass)
DEFAULT_MAX_RETRIES = 2         # the SDK retries transient errors before it raises


def timeout_seconds() -> float:
    """Per-request timeout from LLM_TIMEOUT_SECONDS, or the default. A bad or non-positive value fails fast."""
    raw = env("LLM_TIMEOUT_SECONDS")
    if not raw:
        return DEFAULT_TIMEOUT_SECONDS
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError("LLM_TIMEOUT_SECONDS must be a number of seconds, for example 60") from exc
    if value <= 0:
        raise ValueError("LLM_TIMEOUT_SECONDS must be greater than zero")
    return value


def get_llm(max_tokens: int = 400) -> ChatAnthropic:
    """Return a Haiku-class chat model on Azure AI Foundry (Anthropic endpoint)."""
    endpoint = env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    api_key = env("AZURE_API_KEY")
    model_name = env("AZURE_HAIKU_MODEL_NAME")
    if not endpoint or not api_key or not model_name:
        raise ValueError(
            "LLM settings are missing. Set AZURE_HAIKU_ENDPOINT, AZURE_API_KEY and "
            "AZURE_HAIKU_MODEL_NAME in .env (see .env.example)."
        )
    return ChatAnthropic(model=model_name, api_key=api_key, base_url=endpoint, max_tokens=max_tokens,
                         timeout=timeout_seconds(), max_retries=DEFAULT_MAX_RETRIES)
