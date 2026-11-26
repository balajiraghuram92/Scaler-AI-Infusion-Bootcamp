"""Pydantic v2 contracts for the planner reply, search and fetch results, extracted claims and page records."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CheckSpec(BaseModel):
    """One due-diligence check from the planner. asserted_value is what the brief says; the verdict tests it."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^c[1-9][0-9]*$")
    key: str = Field(pattern=r"^[a-z][a-z0-9_]{2,40}$")
    description: str = Field(min_length=5, max_length=300)  # also used as the search query
    asserted_value: str = Field(min_length=1, max_length=120)


class DiligencePlan(BaseModel):
    """The planner's JSON reply. Any number of checks parses here; the planner node caps them at MAX_CHECKS."""

    model_config = ConfigDict(extra="forbid")

    checks: list[CheckSpec] = Field(min_length=1)

    @field_validator("checks")
    @classmethod
    def _unique_ids(cls, checks: list[CheckSpec]) -> list[CheckSpec]:
        ids = [check.id for check in checks]
        if len(set(ids)) != len(ids):
            raise ValueError("check ids must be unique")
        return checks


class SearchHit(BaseModel):
    """One search result before any check. The URL must be http(s)."""

    url: str = Field(pattern=r"^https?://")
    title: str = ""
    published: date | None = None


class FetchedPage(BaseModel):
    """A page as fetched. The text is untrusted data; it is cleaned before any model sees it."""

    url: str = Field(pattern=r"^https?://")
    domain: str
    fetched: date
    published: date | None = None
    text: str


class ClaimDraft(BaseModel):
    """One claim as the model reports it: a value and the quote it was read from."""

    model_config = ConfigDict(extra="forbid")

    value: str = Field(min_length=1, max_length=120)
    quote: str = Field(min_length=1, max_length=400)


class ClaimReply(BaseModel):
    """The extraction reply for one (check, page) pair."""

    model_config = ConfigDict(extra="forbid")

    claims: list[ClaimDraft] = Field(default_factory=list, max_length=5)


class PageRecord(BaseModel):
    """What the run did with one fetched page. Kept for the sources list and the injection count."""

    check_id: str
    url: str
    domain: str
    fetched: date
    published: date | None
    stripped: int = 0  # instruction-like lines removed from this page
    stripped_samples: list[str] = Field(default_factory=list)  # first few, truncated, for the audit log


class Claim(BaseModel):
    """A grounded claim on one check. Code sets source_id, freshness and superseded_by after extraction."""

    check_id: str
    value: str  # normalised with normalize_value()
    quote: str
    url: str
    source_id: str = ""  # S1, S2 ... assigned by merge
    domain: str
    tier: Literal[1, 2, 3]
    published: date | None
    freshness: Literal["fresh", "stale", "undated", "future"]
    superseded_by: str | None = None  # source_id of the newer claim that replaced this one
