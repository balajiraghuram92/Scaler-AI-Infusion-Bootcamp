"""Provider-agnostic LLM helpers. Config comes from environment variables and fails fast when missing."""

import os

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage


def get_llm(max_tokens: int = 500) -> ChatAnthropic:
    """Build the chat model from env. Raises ValueError rather than return a fallback."""
    endpoint = os.environ.get("AZURE_HAIKU_ENDPOINT", "").strip()
    api_key = os.environ.get("AZURE_API_KEY", "").strip()
    model = os.environ.get("AZURE_HAIKU_MODEL_NAME", "").strip()
    missing = [
        name
        for name, value in (
            ("AZURE_HAIKU_ENDPOINT", endpoint),
            ("AZURE_API_KEY", api_key),
            ("AZURE_HAIKU_MODEL_NAME", model),
        )
        if not value
    ]
    if missing:
        raise ValueError(f"missing LLM config: {', '.join(missing)}")
    # ChatAnthropic appends /v1/messages itself, so strip it from the endpoint first.
    base_url = endpoint.removesuffix("/v1/messages")
    return ChatAnthropic(
        model=model,
        base_url=base_url,
        api_key=api_key,
        max_tokens=max_tokens,
        temperature=0,  # same document, same extraction and verdict (site solution, section 3)
        timeout=30,
        max_retries=2,
    )


def enquire_llm(llm: BaseChatModel, system: str, user: str) -> tuple[str, int]:
    """Return (reply text, total tokens). Tokens go into the audit trail."""
    message = llm.invoke([SystemMessage(content=system), HumanMessage(content=user)])
    usage = message.usage_metadata or {}
    tokens = int(usage.get("input_tokens", 0)) + int(usage.get("output_tokens", 0))
    return message.text, tokens
