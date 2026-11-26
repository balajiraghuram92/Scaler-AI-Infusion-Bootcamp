"""Provider-agnostic LLM helper. Reads environment variable names only. Fails fast when config is missing.

Same env names as Trip Buddy's enquire_llm (Claude Haiku on Azure AI Foundry, ChatAnthropic class).
"""

import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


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
    return ChatAnthropic(model=model, api_key=api_key, base_url=endpoint, max_tokens=max_tokens)
