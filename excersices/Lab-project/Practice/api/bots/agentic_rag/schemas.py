"""Pydantic schemas and fail-closed JSON parser for agentic_rag."""

import json
from typing import Literal, TypeVar

from pydantic import BaseModel, Field, ValidationError

M = TypeVar("M", bound=BaseModel)


class GradeVerdict(BaseModel):
    verdict: Literal["yes", "no"]
    reason: str = ""


class RewrittenQuery(BaseModel):
    query: str = Field(min_length=2, max_length=300)
    reason: str = ""


def strip_fence(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else ""
        cleaned = cleaned.rsplit("```", 1)[0]
    return cleaned.strip()


def parse_grade(raw: str) -> GradeVerdict:
    try:
        return GradeVerdict.model_validate(json.loads(strip_fence(raw)))
    except (json.JSONDecodeError, ValidationError):
        return GradeVerdict(verdict="no", reason="unreadable grader output")


def parse_rewrite(raw: str, previous_query: str) -> str:
    try:
        parsed = RewrittenQuery.model_validate(json.loads(strip_fence(raw)))
        return parsed.query.strip() or previous_query
    except (json.JSONDecodeError, ValidationError):
        cleaned = raw.strip()
        return cleaned if 2 <= len(cleaned) <= 300 else previous_query
