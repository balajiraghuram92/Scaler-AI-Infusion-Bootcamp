"""Provider-agnostic LLM helpers. Settings come from env vars; missing settings fail fast."""

import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel

load_dotenv(override=True)


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(max_tokens: int = 400) -> BaseChatModel:
    """Chat model on Azure AI Foundry (Claude Haiku family), same env names as Trip Buddy."""
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    model = _env("AZURE_HAIKU_MODEL_NAME")
    api_key = _env("AZURE_API_KEY")
    if not endpoint or not model or not api_key:
        raise ValueError(
            "LLM settings missing: set AZURE_HAIKU_ENDPOINT, AZURE_HAIKU_MODEL_NAME and AZURE_API_KEY in .env"
        )
    return ChatAnthropic(
        model=model,
        api_key=api_key,
        base_url=endpoint,
        max_tokens=max_tokens,
        temperature=0,
    )


def enquire_llm(prompt: str, llm: BaseChatModel | None = None, max_tokens: int = 400) -> str:
    """One call. Tests pass a fake `llm`; production passes nothing and gets get_llm()."""
    model = llm if llm is not None else get_llm(max_tokens=max_tokens)
    return str(model.invoke(prompt).content).strip()
