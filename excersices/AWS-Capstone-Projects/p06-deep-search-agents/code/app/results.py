"""Output contracts: one verdict per check, one record per source, and the run result that the report and files are built from."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas import Claim


class Verdict(BaseModel):
    """One check's verdict. Computed in code from tiers, origins and dates; the model never sets it."""

    check_id: str
    key: str = ""
    asserted_value: str
    verdict: Literal["verified", "contradicted", "unknown"]
    current_value: str | None = None
    confidence: float = 0.0  # noisy-OR over the origins behind the verdict; 0.0 for unknown
    reason: str
    supporting: list[str] = Field(default_factory=list)  # source ids that back the current value
    conflicting: list[str] = Field(default_factory=list)  # source ids that disagree with the asserted value
    superseded: list[str] = Field(default_factory=list)  # source ids whose claims were replaced by newer ones


class SourceRecord(BaseModel):
    """A fetched page, once per URL, with the tier, origin, identity and both dates the report needs."""

    source_id: str
    url: str
    domain: str
    origin: str
    tier: Literal[1, 2, 3]
    published: date | None
    fetched: date
    check_ids: list[str] = Field(default_factory=list)
    status: Literal["used", "quarantined", "identity_rejected"] = "used"
    identity: float = 1.0
    stripped: int = 0
    reliability: float = 0.0  # weighted score (checks/reliability.py); reported only, verdicts use tiers


class RunResult(BaseModel):
    """Everything the caller gets back. status is 'stopped_early' whenever a budget limit was hit."""

    status: Literal["complete", "stopped_early", "failed"]
    report_md: str
    verdicts: list[Verdict]
    claims: list[Claim]  # every grounded claim, including superseded and stale ones
    sources: list[SourceRecord]
    stop_reasons: list[str]
    budget_notes: list[str]
    searches: int
    pages: int
    injected_lines: int
    dropped_claims: int
    tokens: int = 0
    usd: float = 0.0
    trace: list[dict] = Field(default_factory=list)
