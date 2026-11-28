"""Provider-agnostic LLM helper. Reads environment variable names only. Fails fast when config is missing.

Same env names as Trip Buddy's enquire_llm (Claude Haiku on Azure AI Foundry, ChatAnthropic class).
LLM_TIMEOUT_S sets the per-call timeout in seconds (default 60). A bad value fails fast, with no fallback.
"""

import math
import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel

DEFAULT_LLM_TIMEOUT_S = 60.0  # reference default (DESIGN section 12, item 4); the learner may change it


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def llm_timeout_seconds() -> float:
    """LLM_TIMEOUT_S as a positive, finite number of seconds. Unset means DEFAULT_LLM_TIMEOUT_S. Anything else raises."""
    raw = _env("LLM_TIMEOUT_S")
    if not raw:
        return DEFAULT_LLM_TIMEOUT_S
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"LLM_TIMEOUT_S must be a number of seconds, got {raw!r}.") from None
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"LLM_TIMEOUT_S must be a positive number of seconds, got {raw!r}.")
    return value


def get_llm(max_tokens: int = 600) -> BaseChatModel:
    load_dotenv()
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    api_key = _env("AZURE_API_KEY")
    model = _env("AZURE_HAIKU_MODEL_NAME")
    if not endpoint or not api_key or not model:
        raise ValueError(
            "LLM endpoint, API key or model name is missing. Set AZURE_HAIKU_ENDPOINT, "
            "AZURE_API_KEY and AZURE_HAIKU_MODEL_NAME in .env (see .env.example)."
        )
    timeout = llm_timeout_seconds()  # checked before the client exists, so a bad value never reaches a request
    return ChatAnthropic(
        model=model, api_key=api_key, base_url=endpoint, max_tokens=max_tokens, timeout=timeout
    )
