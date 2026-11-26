"""Token usage and cost. Cost maths is plain Python with Decimal, never LLM output."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from langchain_core.language_models import BaseChatModel

MILLION = Decimal(1_000_000)
MICRO = Decimal("0.000001")


@dataclass(frozen=True)
class Pricing:
    """Price in USD per one million tokens, as Decimal."""

    input_per_mtok: Decimal
    output_per_mtok: Decimal


@dataclass(frozen=True)
class Usage:
    tokens_in: int = 0
    tokens_out: int = 0
    source: Literal["provider", "estimate", "none"] = "none"


def estimate_tokens(text: str) -> int:
    """Word-count estimate. Used only when the provider reports no usage."""
    return len(text.split())


def add_usage(a: Usage, b: Usage) -> Usage:
    if a.source == "none":
        return b
    if b.source == "none":
        return a
    source = "provider" if a.source == b.source == "provider" else "estimate"
    return Usage(a.tokens_in + b.tokens_in, a.tokens_out + b.tokens_out, source)


def query_cost_usd(usage: Usage, pricing: Pricing) -> Decimal:
    raw = (
        Decimal(usage.tokens_in) * pricing.input_per_mtok
        + Decimal(usage.tokens_out) * pricing.output_per_mtok
    ) / MILLION
    return raw.quantize(MICRO, rounding=ROUND_HALF_UP)


def _content_text(content: object) -> str:
    if isinstance(content, str):
        return content
    parts: list[str] = []
    for part in content if isinstance(content, list) else []:
        parts.append(str(part.get("text", "")) if isinstance(part, dict) else str(part))
    return "".join(parts)


def invoke_with_usage(llm: BaseChatModel, prompt: str) -> tuple[str, Usage]:
    """The single place this app calls a chat model. Reranker and answerer both use it."""
    message = llm.invoke(prompt)
    text = _content_text(message.content).strip()
    meta = getattr(message, "usage_metadata", None)
    if meta:
        usage = Usage(int(meta.get("input_tokens", 0)), int(meta.get("output_tokens", 0)), "provider")
        return text, usage
    return text, Usage(estimate_tokens(prompt), estimate_tokens(text), "estimate")
