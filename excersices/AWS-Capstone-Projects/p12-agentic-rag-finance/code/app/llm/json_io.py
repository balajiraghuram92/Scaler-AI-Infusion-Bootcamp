"""Model text in, validated Pydantic object out. Bad output returns None so the caller can fail closed."""

import json
import re
from typing import TypeVar

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def call_text(model: BaseChatModel, prompt: str) -> str:
    return str(model.invoke(prompt).content).strip()


def parse_json_output(raw: str, schema: type[T]) -> T | None:
    """Strip an optional code fence, parse JSON, validate. Returns None on any failure."""
    cleaned = _FENCE.sub("", raw).strip()
    try:
        return schema.model_validate(json.loads(cleaned))
    except (json.JSONDecodeError, ValidationError):
        return None
