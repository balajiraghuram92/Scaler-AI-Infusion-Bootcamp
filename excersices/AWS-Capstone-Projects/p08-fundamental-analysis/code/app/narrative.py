"""LLM narrative contract: JSON text in, Pydantic out.

A bad reply raises ValueError (pydantic's ValidationError is a ValueError). The caller turns that
into an error report, so one bad reply never crashes the run.
"""

from typing import TypeVar

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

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


async def ask_json(llm: BaseChatModel, system: str, user: str, model: type[T]) -> T:
    reply = await llm.ainvoke([SystemMessage(content=system), HumanMessage(content=user)])
    return parse_json_text(str(reply.content), model)
