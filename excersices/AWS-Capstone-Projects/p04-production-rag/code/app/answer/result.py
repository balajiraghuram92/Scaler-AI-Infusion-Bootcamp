"""Build the AnswerResult the API returns, and the copy served from the semantic cache.

A cache hit makes no LLM call, so its tokens and cost are zero. Its citations and text are the stored ones.
"""

import logging
import uuid
from decimal import Decimal

from app.cost import Pricing, Usage, query_cost_usd
from app.obs import log_event
from app.schemas import AnswerResult, Citation


def new_trace_id() -> str:
    return uuid.uuid4().hex


def build_result(
    pricing: Pricing,
    trace_id: str,
    tenant_id: str,
    question: str,
    answer: str,
    citations: list[Citation],
    candidates: int,
    stripped: int,
    fallback: bool,
    usage: Usage,
    stage_ms: dict[str, float],
) -> AnswerResult:
    cost = query_cost_usd(usage, pricing)
    result = AnswerResult(
        trace_id=trace_id,
        answer=answer,
        grounded=bool(citations),
        citations=citations,
        candidates=candidates,
        injection_lines_stripped=stripped,
        reranker_fallback=fallback,
        tokens_in=usage.tokens_in,
        tokens_out=usage.tokens_out,
        token_source=usage.source,
        cost_usd=cost,
        stage_ms=dict(stage_ms),
    )
    log_event(
        "ask_completed",
        trace_id=trace_id,
        tenant_id=tenant_id,
        question_chars=len(question),
        grounded=result.grounded,
        citations=len(citations),
        candidates=candidates,
        reranker_fallback=fallback,
        injection_lines_stripped=stripped,
        tokens_in=usage.tokens_in,
        tokens_out=usage.tokens_out,
        token_source=usage.source,
        cost_usd=str(cost),
        stage_ms=result.stage_ms,
    )
    return result


def from_cache(
    cached: AnswerResult, trace_id: str, tenant_id: str, question: str, stage_ms: dict[str, float]
) -> AnswerResult:
    result = cached.model_copy(
        update={
            "trace_id": trace_id,
            "cache_hit": True,
            "tokens_in": 0,
            "tokens_out": 0,
            "token_source": "none",
            "cost_usd": Decimal("0"),
            "stage_ms": dict(stage_ms),
        }
    )
    log_event(
        "ask_completed",
        log_level=logging.INFO,
        trace_id=trace_id,
        tenant_id=tenant_id,
        question_chars=len(question),
        grounded=result.grounded,
        citations=len(result.citations),
        cache_hit=True,
        cost_usd="0",
        stage_ms=result.stage_ms,
    )
    return result
