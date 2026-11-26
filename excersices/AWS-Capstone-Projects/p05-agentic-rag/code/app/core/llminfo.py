"""Provider-agnostic model helpers. Config is read inside each call, never at import.

LLM_PROVIDER picks the laptop model ("ollama") or the Azure AI Foundry model ("azure").
Missing or unknown config raises ValueError that names the variables, never their values.
Nothing here returns a fallback answer.
"""

import os

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import AzureOpenAIEmbeddings

DEFAULT_API_VERSION = "2024-10-21"
AZURE_TIMEOUT_S = 30.0
OLLAMA_TIMEOUT_S = 120.0  # a laptop model can take a long time to produce its first token


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(max_tokens: int = 400) -> BaseChatModel:
    """Chat model for the agent. Temperature 0 so repeated runs are comparable."""
    provider = _env("LLM_PROVIDER").lower()
    if provider == "ollama":
        return _ollama_llm(max_tokens)
    if provider == "azure":
        return _azure_llm(max_tokens)
    raise ValueError("LLM_PROVIDER must be 'ollama' or 'azure' (set it in .env)")


def _ollama_llm(max_tokens: int) -> ChatOllama:
    base_url = _env("OLLAMA_BASE_URL")
    model = _env("OLLAMA_MODEL")
    if not base_url or not model:
        raise ValueError("Ollama config incomplete: set OLLAMA_BASE_URL and OLLAMA_MODEL in .env")
    return ChatOllama(
        model=model,
        base_url=base_url,
        num_predict=max_tokens,
        temperature=0,
        client_kwargs={"timeout": OLLAMA_TIMEOUT_S},
    )


def _azure_llm(max_tokens: int) -> ChatAnthropic:
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    model = _env("AZURE_HAIKU_MODEL_NAME")
    api_key = _env("AZURE_API_KEY")
    if not endpoint or not model or not api_key:
        raise ValueError(
            "Azure LLM config incomplete: set AZURE_HAIKU_ENDPOINT, AZURE_HAIKU_MODEL_NAME "
            "and AZURE_API_KEY in .env"
        )
    return ChatAnthropic(
        model=model,
        api_key=api_key,
        base_url=endpoint,
        max_tokens=max_tokens,
        temperature=0,
        timeout=AZURE_TIMEOUT_S,
    )


def enquire_llm(prompt: str, max_tokens: int = 200) -> str:
    """One-shot text call for smoke checks (cli --ping). Graph nodes use the model they are given."""
    reply = get_llm(max_tokens=max_tokens).invoke(prompt)
    return str(reply.content).strip()


def get_embeddings(dim: int = 768) -> AzureOpenAIEmbeddings:
    """Azure OpenAI embeddings. The v1 graph does not call this yet; the persistent store phase does."""
    if dim <= 0:
        raise ValueError("dim must be a positive integer")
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
        dimensions=dim,
    )
