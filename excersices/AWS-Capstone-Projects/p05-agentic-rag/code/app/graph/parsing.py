"""Turns model text into Pydantic objects. A failure is explicit, and each caller decides what it means.

Local reasoning models (for example deepseek-r1 on Ollama) wrap their thinking in <think> tags,
and chat models often wrap JSON in code fences. Both are removed before validation.
"""

import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.graph.schemas import RouteDecision, YesNoGrade

ModelT = TypeVar("ModelT", bound=BaseModel)
_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)
_CODE_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def parse_model(raw: str, model: type[ModelT]) -> ModelT:
    """Strip reasoning blocks and fences, take the outer JSON object, validate it. Raises ValueError."""
    text = _THINK_BLOCK.sub("", raw or "").strip()
    fence = _CODE_FENCE.search(text)
    if fence:
        text = fence.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        raise ValueError(f"no JSON object in model output for {model.__name__}")
    try:
        return model.model_validate_json(text[start : end + 1])
    except ValidationError as exc:
        raise ValueError(f"model output does not match {model.__name__}") from exc


def parse_route(raw: str) -> RouteDecision:
    """Unreadable router output goes to the handbook, which is the default source."""
    try:
        return parse_model(raw, RouteDecision)
    except ValueError:
        return RouteDecision(route="pdf", reason="router output unreadable")


def parse_grade(raw: str) -> YesNoGrade:
    """Fail closed: unreadable grader output counts as 'no'."""
    try:
        return parse_model(raw, YesNoGrade)
    except ValueError:
        return YesNoGrade(verdict="no", reason="grader output unreadable")
