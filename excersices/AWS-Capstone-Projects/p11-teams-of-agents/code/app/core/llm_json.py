"""Model text -> Pydantic model. Bad JSON raises LLMOutputError, which the node guard treats as a failure."""

import json
from typing import TypeVar

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, ValidationError

from app.core.llminfo import enquire_llm

M = TypeVar("M", bound=BaseModel)


class LLMOutputError(ValueError):
    """The model reply was not JSON that matches the schema."""


def strip_fence(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else ""
        cleaned = cleaned.rsplit("```", 1)[0]
    return cleaned.strip()


def parse_model(text: str, model: type[M]) -> M:
    try:
        return model.model_validate(json.loads(strip_fence(text)))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise LLMOutputError(f"reply is not valid {model.__name__} JSON: {exc}") from exc


def ask_json(llm: BaseChatModel, prompt: str, model: type[M]) -> M:
    return parse_model(enquire_llm(prompt, llm=llm), model)
