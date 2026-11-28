"""Provider-agnostic model and embedding factories, mirroring Lab-project/Practice/api/core/llminfo.py.

Config is read at call time, not import time. Missing config raises ValueError. There is no fallback answer.
"""

import os

from anthropic import APIConnectionError, APITimeoutError, InternalServerError, RateLimitError
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_openai import AzureOpenAIEmbeddings

load_dotenv()

# Provider errors worth one more try (S15): timeouts, dropped connections, rate limits and 5xx. Anything else fails
# closed at once. Kept here because the exception classes belong to the provider SDK, which this file already imports.
LLM_TRANSIENT: tuple[type[BaseException], ...] = (
    TimeoutError, ConnectionError, APIConnectionError, APITimeoutError, RateLimitError, InternalServerError,
)


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(max_tokens: int = 500) -> BaseChatModel:
    """Chat model for policy answers and graders: Claude through the Azure AI Foundry base URL."""
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    api_key = _env("AZURE_API_KEY")
    model_name = _env("AZURE_HAIKU_MODEL_NAME")
    if not endpoint or not api_key or not model_name:
        raise ValueError(
            "LLM endpoint, API key or model name is missing. "
            "Set AZURE_HAIKU_ENDPOINT, AZURE_API_KEY and AZURE_HAIKU_MODEL_NAME in .env (see code/.env.example)."
        )
    return ChatAnthropic(
        model=model_name,
        api_key=api_key,
        base_url=endpoint,
        max_tokens=max_tokens,
        temperature=0,
    )


def get_embeddings(dim: int) -> Embeddings:
    """Embeddings for a policy store that uses vectors (Azure OpenAI embedding deployment)."""
    endpoint = _env("AZURE_OPENAI_ENDPOINT").rstrip("/")
    api_key = _env("AZURE_API_KEY")
    deployment = _env("AZURE_OPENAI_EMBED_DEPLOYMENT")
    if not endpoint or not api_key or not deployment:
        raise ValueError(
            "Embedding endpoint, API key or deployment name is missing. "
            "Set AZURE_OPENAI_ENDPOINT, AZURE_API_KEY and AZURE_OPENAI_EMBED_DEPLOYMENT in .env."
        )
    if dim < 1:
        raise ValueError("dim must be at least 1")
    return AzureOpenAIEmbeddings(
        azure_endpoint=endpoint,
        api_key=api_key,
        azure_deployment=deployment,
        api_version=_env("AZURE_OPENAI_API_VERSION") or "2024-10-21",
        dimensions=dim,
    )
