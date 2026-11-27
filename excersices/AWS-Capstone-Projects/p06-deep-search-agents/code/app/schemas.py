"""Pydantic v2 contracts for the planner reply, the company profile, search and fetch results, claims and page records."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CheckSpec(BaseModel):
    """One due-diligence check from the planner. asserted_value is what the brief says; the verdict tests it."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^c[1-9][0-9]*$")
    key: str = Field(pattern=r"^[a-z][a-z0-9_]{2,40}$")  # field name; picks the freshness half-life
    description: str = Field(min_length=5, max_length=300)  # also used as the search query
    asserted_value: str = Field(min_length=1, max_length=120)
    lens: Literal["entity", "claim", "time", "source_type", "decision"] = "claim"  # which decomposition lens (course Module 3)
    priority: Literal["high", "medium", "low"] = "medium"  # the planner's cap keeps high priority checks first


class DiligencePlan(BaseModel):
    """The planner's JSON reply. Any number of checks parses here; the planner node caps them."""

    model_config = ConfigDict(extra="forbid")

    checks: list[CheckSpec] = Field(min_length=1)

    @field_validator("checks")
    @classmethod
    def _unique_ids(cls, checks: list[CheckSpec]) -> list[CheckSpec]:
        ids = [check.id for check in checks]
        if len(set(ids)) != len(ids):
            raise ValueError("check ids must be unique")
        return checks


class EntityAnchor(BaseModel):
    """The company under research: the identity anchors a page must match, and the look-alikes to exclude."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=80)
    city: str = Field(min_length=2, max_length=60)
    country: str = Field(min_length=2, max_length=60)
    industry: list[str] = Field(min_length=1)
    official_domain: str = Field(min_length=3, max_length=120)
    lookalikes: list[str] = Field(default_factory=list)
    other_cities: list[str] = Field(default_factory=list)  # a page naming one of these (and not the sample city) is another company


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
    last_updated: date | None = None  # from the Last-Modified header, when the server sends one
    text: str


class ClaimDraft(BaseModel):
    """One claim as the model reports it: a value, the quote it was read from, and the date the fact happened if the quote gives one."""

    model_config = ConfigDict(extra="forbid")

    value: str = Field(min_length=1, max_length=120)
    quote: str = Field(min_length=1, max_length=400)
    event_date: date | None = None  # kept only when its year appears in the quote (extract.py)

    @field_validator("event_date", mode="before")
    @classmethod
    def _null_text_is_none(cls, value: object) -> object:
        return None if value in (None, "", "null", "None") else value


class ClaimReply(BaseModel):
    """The extraction reply for one (check, page) pair."""

    model_config = ConfigDict(extra="forbid")

    claims: list[ClaimDraft] = Field(default_factory=list, max_length=5)


class PageRecord(BaseModel):
    """What the run did with one fetched page: used, quarantined or rejected by the identity gate."""

    check_id: str
    url: str
    domain: str
    fetched: date
    published: date | None
    status: Literal["used", "quarantined", "identity_rejected"] = "used"
    identity: float = 1.0  # identity score in [0, 1]; 1.0 when the gate is off
    stripped: int = 0  # instruction-like items removed from this page
    stripped_samples: list[str] = Field(default_factory=list)  # first few, truncated, for the audit log
    shingles: frozenset[str] = frozenset()  # 5-word shingles of the cleaned text, for copy detection


class Claim(BaseModel):
    """A grounded claim on one check. Code sets source_id, origin, freshness and superseded_by after extraction."""

    check_id: str
    value: str  # normalised with normalize_value()
    quote: str
    url: str
    source_id: str = ""  # S1, S2 ... assigned by merge
    domain: str
    origin: str = ""  # domain of the origin page; copies carry their origin's domain
    tier: Literal[1, 2, 3]
    published: date | None  # publication date (the page's first appearance)
    event_date: date | None = None  # when the fact happened, if the quote says so
    last_updated: date | None = None  # when the page last changed, if the server says so
    freshness: Literal["fresh", "stale", "undated", "future"]  # judged on event, then last-updated, then published date
    freshness_score: float = 0.0  # 0.5 ** (age / half-life); 0.0 when undated or future
    superseded_by: str | None = None  # source_id of the newer claim that replaced this one
