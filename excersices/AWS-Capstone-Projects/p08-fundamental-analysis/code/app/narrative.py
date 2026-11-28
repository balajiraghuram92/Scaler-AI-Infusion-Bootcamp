"""LLM narrative contract: JSON text in, Pydantic out.

A bad reply raises ValueError (pydantic's ValidationError is a ValueError). The caller turns that
into an error report, so one bad reply never crashes the run.
"""

from typing import TypeVar

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.budget import RunBudget

T = TypeVar("T", bound=BaseModel)


class LLMAnalystJSON(BaseModel):
    narrative: str = Field(min_length=1, max_length=1200)
    key_points: list[str] = Field(min_length=1, max_length=5)


class LLMSynthesisJSON(BaseModel):
    thesis: str = Field(min_length=1, max_length=1500)
    what_would_change_our_mind: list[str] = Field(min_length=1, max_length=5)


def parse_json_text(text: str, model: type[T]) -> T:
    """Parse the reply, removing a markdown code fence if the model added one."""
    body = text.strip()
    if body.startswith("```"):
        body = body.strip("`").removeprefix("json").strip()
    return model.model_validate_json(body)


def usage_tokens(reply: object) -> tuple[int, int]:
    """(input, output) tokens the provider reported for one reply. Missing usage counts as zero."""
    usage = getattr(reply, "usage_metadata", None) or {}
    return int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))


async def ask_json(
    llm: BaseChatModel, system: str, user: str, model: type[T], budget: RunBudget | None = None
) -> T:
    if budget is not None:
        budget.check()  # refuse the call when the run has already spent its cap
    reply = await llm.ainvoke([SystemMessage(content=system), HumanMessage(content=user)])
    if budget is not None:
        budget.charge(*usage_tokens(reply))  # charged before parsing: a bad reply still costs money
    return parse_json_text(str(reply.content), model)
