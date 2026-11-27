"""Pydantic v2 contracts shared by the planner, the search tool, the checks and the memo writer."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_QUESTION_CHARS = 500  # DESIGN F1


def check_question(text: str) -> str:
    """Return the stripped question, or raise ValueError before any model or search call is made.
    The error names the length and the limit, and never echoes the question."""
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("the research question is empty")
    if len(cleaned) > MAX_QUESTION_CHARS:
        raise ValueError(f"the research question is {len(cleaned)} characters; the limit is {MAX_QUESTION_CHARS}")
    return cleaned


class ResearchPlan(BaseModel):
    """The planner's JSON reply. At most five sub-questions; anything else fails validation."""

    model_config = ConfigDict(extra="forbid")

    sub_questions: list[str] = Field(min_length=1, max_length=5)

    @field_validator("sub_questions")
    @classmethod
    def _strip_and_check(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value for value in cleaned):
            raise ValueError("sub-questions must not be empty")
        return cleaned


class SearchHit(BaseModel):
    """One search result before any check. The URL must be http(s)."""

    url: str = Field(pattern=r"^https?://")
    title: str = ""
    text: str
    published: date | None = None


class Source(SearchHit):
    """A hit that passed the checks. The id (S1, S2, ...) is what the memo cites."""

    id: str
    domain: str


class Withheld(BaseModel):
    """A memo sentence the number guard removed, and the rule it broke."""

    sentence: str
    reason: Literal["not_in_sources", "needs_two_domains"]


class MemoCheck(BaseModel):
    """Result of the number guard on one memo draft."""

    kept: list[str]
    withheld: list[Withheld]
    unknown_citations: list[str]
