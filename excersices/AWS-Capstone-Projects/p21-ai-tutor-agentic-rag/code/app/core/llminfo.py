"""Provider-agnostic LLM and embedding helpers for Azure AI Foundry.

Config is read inside each function, so importing this module never needs env vars.
Missing config raises ValueError. Nothing here returns a fallback answer.
"""

import os

from langchain_anthropic import ChatAnthropic
from langchain_openai import AzureOpenAIEmbeddings

DEFAULT_API_VERSION = "2024-10-21"


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(max_tokens: int = 400) -> ChatAnthropic:
    """Chat model on Azure AI Foundry (Claude Haiku deployment). Temperature 0 for repeatable output."""
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    model = _env("AZURE_HAIKU_MODEL_NAME")
    api_key = _env("AZURE_API_KEY")
    if not endpoint or not model or not api_key:
        raise ValueError(
            "LLM config incomplete: set AZURE_HAIKU_ENDPOINT, AZURE_HAIKU_MODEL_NAME "
            "and AZURE_API_KEY in .env"
        )
    return ChatAnthropic(
        model=model,
        api_key=api_key,
        base_url=endpoint,
        max_tokens=max_tokens,
        temperature=0,
    )


def get_embeddings(dimensions: int = 768) -> AzureOpenAIEmbeddings:
    """Embedding model on Azure OpenAI. `dimensions` must match the pgvector column."""
    if dimensions <= 0:
        raise ValueError("dimensions must be a positive integer")
    endpoint = _env("AZURE_OPENAI_ENDPOINT").rstrip("/")
    deployment = _env("AZURE_OPENAI_EMBED_DEPLOYMENT")
    api_key = _env("AZURE_API_KEY")
    api_version = _env("AZURE_OPENAI_API_VERSION") or DEFAULT_API_VERSION
    if not endpoint or not deployment or not api_key:
        raise ValueError(
            "Embedding config incomplete: set AZURE_OPENAI_ENDPOINT, "
            "AZURE_OPENAI_EMBED_DEPLOYMENT and AZURE_API_KEY in .env"
        )
    return AzureOpenAIEmbeddings(
        azure_endpoint=endpoint,
        api_key=api_key,
        azure_deployment=deployment,
        api_version=api_version,
        dimensions=dimensions,
    )
