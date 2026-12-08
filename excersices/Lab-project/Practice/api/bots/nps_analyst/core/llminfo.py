"""Provider-agnostic LLM helpers. Every call goes through a LangChain chat model."""

import json
import os
from typing import Any, TypeVar

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


DEFAULT_TIMEOUT_SECONDS = 60.0  # per request; LLM_TIMEOUT_SECONDS overrides it
DEFAULT_MAX_RETRIES = 2         # SDK retries transient errors (429, 5xx, timeouts) before raising


def _timeout_seconds() -> float:
    raw = _env("LLM_TIMEOUT_SECONDS")
    if not raw:
        return DEFAULT_TIMEOUT_SECONDS
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError("LLM_TIMEOUT_SECONDS must be a number of seconds, for example 60") from exc
    if value <= 0:
        raise ValueError("LLM_TIMEOUT_SECONDS must be greater than zero")
    return value


def get_llm(max_tokens: int = 500) -> BaseChatModel:
    """Claude Haiku on Azure AI Foundry. Fails fast when the config is missing."""
    endpoint = _env("AZURE_HAIKU_ENDPOINT").rstrip("/").removesuffix("/v1/messages")
    api_key = _env("AZURE_API_KEY")
    model_name = _env("AZURE_HAIKU_MODEL_NAME")
    if not endpoint or not api_key or not model_name:
        raise ValueError(
            "LLM endpoint, API key or model name is missing: set AZURE_HAIKU_ENDPOINT, "
            "AZURE_API_KEY and AZURE_HAIKU_MODEL_NAME."
        )
    return ChatAnthropic(
        model=model_name,
        api_key=api_key,
        base_url=endpoint,
        max_tokens=max_tokens,
        timeout=_timeout_seconds(),
        max_retries=DEFAULT_MAX_RETRIES,
    )


def _as_text(content: Any) -> str:
    """Extract plain text from string or Anthropic content-block lists (skipping thinking blocks)."""
    if isinstance(content, str):
        return content.strip()
    parts: list[str] = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict) and block.get("type") == "text":
            parts.append(str(block.get("text", "")))
    return "".join(parts).strip()


def parse_model(text: str, schema: type[T]) -> T:
    """Pull the first JSON object out of the reply and validate it. Raises ValueError on bad output."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError(f"LLM reply has no JSON object for {schema.__name__}")
    try:
        data = json.loads(text[start : end + 1])
        return schema.model_validate(data)
    except (json.JSONDecodeError, ValueError) as exc:
        raise ValueError(f"LLM reply is not valid {schema.__name__} JSON: {exc}") from exc


def enquire_text(model: BaseChatModel, system: str, user: str) -> str:
    """One call, free text back (used by the writer, which returns Markdown)."""
    reply = model.invoke([SystemMessage(content=system), HumanMessage(content=user)])
    return _as_text(reply.content)


def enquire_llm(model: BaseChatModel, system: str, user: str, schema: type[T]) -> T:
    """One call, one typed answer. Tests pass a fake model into this same function."""
    return parse_model(enquire_text(model, system, user), schema)
