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


# The variable that names the model, per role and provider. No default: a missing name fails at startup.
MODEL_VARS = {
    "main": {"ollama": "OLLAMA_MODEL", "azure": "AZURE_HAIKU_MODEL_NAME"},
    "fast": {"ollama": "OLLAMA_FAST_MODEL", "azure": "AZURE_HAIKU_FAST_MODEL_NAME"},
}


def get_llm(max_tokens: int = 400) -> BaseChatModel:
    """Main brain: router, generator and the two LLM checks. Temperature 0 so repeated runs are comparable."""
    return _chat_model(max_tokens, "main")


def get_fast_llm(max_tokens: int = 200) -> BaseChatModel:
    """Second, smaller model for the per-passage document grader (the site's fast RAG LLM).

    It may name the same deployment as get_llm; the variable must still be set, so the choice is visible.
    """
    return _chat_model(max_tokens, "fast")


def _chat_model(max_tokens: int, role: str) -> BaseChatModel:
    provider = _env("LLM_PROVIDER").lower()
    if provider == "ollama":
        return _ollama_llm(max_tokens, MODEL_VARS[role]["ollama"])
    if provider == "azure":
        return _azure_llm(max_tokens, MODEL_VARS[role]["azure"])
    raise ValueError("LLM_PROVIDER must be 'ollama' or 'azure' (set it in .env)")


def _ollama_llm(max_tokens: int, model_var: str) -> ChatOllama:
    base_url = _env("OLLAMA_BASE_URL")
    model = _env(model_var)
    if not base_url or not model:
        raise ValueError(f"Ollama config incomplete: set OLLAMA_BASE_URL and {model_var} in .env")
    return ChatOllama(
        model=model,
        base_url=base_url,
        num_predict=max_tokens,
        temperature=0,
        client_kwargs={"timeout": OLLAMA_TIMEOUT_S},
    )


def _azure_llm(max_tokens: int, model_var: str) -> ChatAnthropic:
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    model = _env(model_var)
    api_key = _env("AZURE_API_KEY")
    if not endpoint or not model or not api_key:
        raise ValueError(
            f"Azure LLM config incomplete: set AZURE_HAIKU_ENDPOINT, {model_var} "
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
