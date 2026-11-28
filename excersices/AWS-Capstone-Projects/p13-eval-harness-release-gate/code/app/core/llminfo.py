"""Provider-agnostic LLM factory. Reads env names only; fails fast when config is missing."""
import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel

load_dotenv()


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(max_tokens: int = 400, timeout_s: float = 30.0) -> BaseChatModel:
    """Return the chat model used for rationales and the judge. Read at call time, not import time."""
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    api_key = _env("AZURE_API_KEY")
    model_name = _env("AZURE_HAIKU_MODEL_NAME")
    if not endpoint or not api_key or not model_name:
        raise ValueError(
            "LLM endpoint, API key or model name is missing. "
            "Set AZURE_HAIKU_ENDPOINT, AZURE_API_KEY and AZURE_HAIKU_MODEL_NAME in .env (see .env.example)."
        )
    if timeout_s <= 0:
        raise ValueError("timeout_s must be greater than 0 seconds")  # a zero timeout would fail every call
    return ChatAnthropic(
        model=model_name,
        api_key=api_key,
        base_url=endpoint,
        max_tokens=max_tokens,
        temperature=0,
        default_request_timeout=timeout_s,  # no model call may hang forever; kwarg name verified on first install
    )
