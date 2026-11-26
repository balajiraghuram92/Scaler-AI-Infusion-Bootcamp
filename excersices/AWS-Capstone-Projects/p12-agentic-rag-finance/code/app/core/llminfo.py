"""Provider-agnostic model helpers: get_llm, enquire_llm, get_embeddings. Each one fails fast when its settings are missing."""

import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_openai import AzureOpenAIEmbeddings

load_dotenv()  # reads .env in the working directory; real environment variables win


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def get_llm(max_tokens: int = 400) -> ChatAnthropic:
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    model_name = _env("AZURE_HAIKU_MODEL_NAME")
    api_key = _env("AZURE_API_KEY")
    if not endpoint or not model_name or not api_key:
        raise ValueError("Chat model endpoint, model name or API key is missing; see .env.example for the names.")
    return ChatAnthropic(
        model=model_name,
        api_key=api_key,
        base_url=endpoint,
        max_tokens=max_tokens,
        temperature=0,
    )


def enquire_llm(prompt: str, max_tokens: int = 400) -> str:
    return str(get_llm(max_tokens).invoke(prompt).content).strip()


def get_embeddings(dim: int = 512) -> AzureOpenAIEmbeddings:
    endpoint = _env("AZURE_OPENAI_ENDPOINT").rstrip("/")
    deployment = _env("AZURE_OPENAI_EMBED_DEPLOYMENT")
    api_key = _env("AZURE_API_KEY")
    if not endpoint or not deployment or not api_key:
        raise ValueError("Embedding endpoint, deployment or API key is missing; see .env.example for the names.")
    return AzureOpenAIEmbeddings(
        azure_endpoint=endpoint,
        api_key=api_key,
        azure_deployment=deployment,
        api_version=_env("AZURE_OPENAI_API_VERSION") or "2024-10-21",
        dimensions=dim,
    )
