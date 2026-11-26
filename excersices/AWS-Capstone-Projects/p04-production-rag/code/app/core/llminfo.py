"""Provider-agnostic LLM and embedding factories. Fail fast; no hard-coded fallback answers.

LLM_PROVIDER: anthropic | azure_openai | openai_compatible | ollama
EMBED_PROVIDER: azure_openai | openai_compatible | ollama
"""

import os

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def _require(context: str, names: tuple[str, ...]) -> dict[str, str]:
    values = {name: _env(name) for name in names}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise ValueError(f"{context} needs these variables in .env: {', '.join(missing)}")
    return values


def get_llm(max_tokens: int = 400) -> BaseChatModel:
    provider = _env("LLM_PROVIDER")
    if provider == "anthropic":
        v = _require("LLM_PROVIDER=anthropic", ("LLM_MODEL", "LLM_API_KEY", "LLM_BASE_URL"))
        from langchain_anthropic import ChatAnthropic

        base = v["LLM_BASE_URL"].rstrip("/").removesuffix("/v1/messages")
        return ChatAnthropic(model=v["LLM_MODEL"], api_key=v["LLM_API_KEY"], base_url=base, max_tokens=max_tokens)
    if provider == "azure_openai":
        v = _require(
            "LLM_PROVIDER=azure_openai",
            ("LLM_MODEL", "LLM_API_KEY", "LLM_BASE_URL", "LLM_API_VERSION"),
        )
        from langchain_openai import AzureChatOpenAI

        return AzureChatOpenAI(
            azure_endpoint=v["LLM_BASE_URL"],
            api_key=v["LLM_API_KEY"],
            api_version=v["LLM_API_VERSION"],
            azure_deployment=v["LLM_MODEL"],
            max_tokens=max_tokens,
        )
    if provider == "openai_compatible":
        v = _require("LLM_PROVIDER=openai_compatible", ("LLM_MODEL", "LLM_API_KEY", "LLM_BASE_URL"))
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=v["LLM_MODEL"], api_key=v["LLM_API_KEY"], base_url=v["LLM_BASE_URL"], max_tokens=max_tokens)
    if provider == "ollama":
        v = _require("LLM_PROVIDER=ollama", ("LLM_MODEL", "LLM_BASE_URL"))
        from langchain_ollama import ChatOllama

        return ChatOllama(model=v["LLM_MODEL"], base_url=v["LLM_BASE_URL"], num_predict=max_tokens)
    raise ValueError(
        "LLM_PROVIDER must be one of anthropic, azure_openai, openai_compatible, ollama "
        f"(got {provider!r})"
    )


def get_embeddings(dim: int = 768) -> Embeddings:
    provider = _env("EMBED_PROVIDER")
    if provider == "azure_openai":
        v = _require(
            "EMBED_PROVIDER=azure_openai",
            ("EMBED_MODEL", "EMBED_API_KEY", "EMBED_BASE_URL", "EMBED_API_VERSION"),
        )
        from langchain_openai import AzureOpenAIEmbeddings

        return AzureOpenAIEmbeddings(
            azure_endpoint=v["EMBED_BASE_URL"],
            api_key=v["EMBED_API_KEY"],
            api_version=v["EMBED_API_VERSION"],
            azure_deployment=v["EMBED_MODEL"],
            dimensions=dim,
        )
    if provider == "openai_compatible":
        v = _require("EMBED_PROVIDER=openai_compatible", ("EMBED_MODEL", "EMBED_API_KEY", "EMBED_BASE_URL"))
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(model=v["EMBED_MODEL"], api_key=v["EMBED_API_KEY"], base_url=v["EMBED_BASE_URL"], dimensions=dim)
    if provider == "ollama":
        v = _require("EMBED_PROVIDER=ollama", ("EMBED_MODEL", "EMBED_BASE_URL"))
        from langchain_ollama import OllamaEmbeddings

        return OllamaEmbeddings(model=v["EMBED_MODEL"], base_url=v["EMBED_BASE_URL"])
    raise ValueError(
        "EMBED_PROVIDER must be one of azure_openai, openai_compatible, ollama "
        f"(got {provider!r})"
    )
