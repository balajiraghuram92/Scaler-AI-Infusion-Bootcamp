"""Model factory. Reads the Azure settings when called, and fails fast when one is missing."""
import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel

from app.config import llm_timeout_s_from_env

load_dotenv(override=True)


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(max_tokens: int = 500, temperature: float = 0.0) -> BaseChatModel:
    """Temperature 0 by default: the same question gives the same plan and the same memo wording as far as the model allows."""
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    api_key = _env("AZURE_API_KEY")
    model = _env("AZURE_HAIKU_MODEL_NAME")
    if not endpoint or not api_key or not model:
        raise ValueError(
            "LLM endpoint, API key or model name is missing: set AZURE_HAIKU_ENDPOINT, "
            "AZURE_API_KEY and AZURE_HAIKU_MODEL_NAME in .env (see .env.example)."
        )
    timeout_s = llm_timeout_s_from_env()  # LLM_TIMEOUT_S, default 60; a bad value raises ValueError here
    return ChatAnthropic(
        model=model,
        api_key=api_key,
        base_url=endpoint,
        max_tokens=max_tokens,
        temperature=temperature,
        timeout=timeout_s,  # ChatAnthropic field default_request_timeout (alias "timeout")
    )
