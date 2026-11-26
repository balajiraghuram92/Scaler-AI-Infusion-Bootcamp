"""Provider-agnostic LLM helper. Config comes from env vars; missing config fails fast with ValueError."""

import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic

DEFAULT_MAX_TOKENS = 500


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(max_tokens: int = DEFAULT_MAX_TOKENS) -> ChatAnthropic:
    """Build the chat model. It makes no network call until it is invoked."""
    if max_tokens <= 0:
        raise ValueError("max_tokens must be a positive integer")
    load_dotenv()  # reads code/.env if present; never overrides variables already set
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    model_name = _env("AZURE_HAIKU_MODEL_NAME")
    api_key = _env("AZURE_API_KEY")
    if not endpoint or not model_name or not api_key:
        raise ValueError(
            "LLM endpoint, model name or API key is missing. Set AZURE_HAIKU_ENDPOINT, "
            "AZURE_HAIKU_MODEL_NAME and AZURE_API_KEY (see .env.example)."
        )
    return ChatAnthropic(
        model=model_name,
        api_key=api_key,
        base_url=endpoint,
        max_tokens=max_tokens,
        temperature=0.0,
    )
