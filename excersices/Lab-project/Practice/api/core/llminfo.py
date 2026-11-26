import os
from dotenv import load_dotenv
load_dotenv(override=True)

from langchain_openai import AzureOpenAIEmbeddings
from langchain_anthropic import ChatAnthropic

from functools import lru_cache
from typing import Any

def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()

embed_endpoint   = _env("AZURE_OPENAI_ENDPOINT").rstrip("/")
haiku_endpoint   = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
deployment       = _env("AZURE_OPENAI_EMBED_DEPLOYMENT")
haiku_deployment = _env("AZURE_HAIKU_MODEL_NAME")
api_key          = _env("AZURE_API_KEY")
api_version      = _env("AZURE_OPENAI_API_VERSION") or "2024-10-21"


def get_embeddings(dimensions: int = 768) -> AzureOpenAIEmbeddings:
    if not embed_endpoint or not api_key or not deployment:
        raise ValueError(
            "Embedding Base URL / API KEY / Embedding LLM Deployment name were provided incorrectly, please check .env."
        )
    return AzureOpenAIEmbeddings(
        azure_endpoint=embed_endpoint,
        api_key=api_key,
        azure_deployment=deployment,
        api_version=api_version,
        dimensions=dimensions,
    )

def extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
        return "".join(parts).strip()
    return str(content).strip()

@lru_cache(maxsize=8)
def get_llm(
    max_tokens: int = 500,
    timeout: float = 30.0,
    max_retries: int = 2,
) -> ChatAnthropic:
    if not haiku_endpoint or not api_key or not haiku_deployment:
            raise ValueError(
                "LLM Base URL / API KEY / LLM Deployment name were provided incorrectly, please check .env."
            )
        
    return ChatAnthropic(
            model=haiku_deployment,
            api_key=api_key,
            base_url=haiku_endpoint,
            max_tokens=max_tokens,
            default_request_timeout=timeout,
            max_retries=max_retries,
        )

get_chat_model = get_llm

def enquire_llm(prompt: str) -> str: 
    llm = get_llm(max_tokens=250)
    return extract_text(llm.invoke(prompt).content)

