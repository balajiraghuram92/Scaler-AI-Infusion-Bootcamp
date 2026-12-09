"""Pydantic v2 data models for the localizer pipeline, plus loaders for the synthetic fixtures."""

import json
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bots.localizer.hashing import source_hash

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


class ItemState(StrEnum):
    """Lifecycle of one string through the pipeline."""

    NEW = "new"
    MT_DONE = "mt_done"
    SCANNED = "scanned"
    BATCH_PENDING = "batch_pending"
    SCORED = "scored"
    APPROVED = "approved"
    RETURNED = "returned"
    NEEDS_HUMAN = "needs_human"


class Issue(BaseModel):
    """One finding from a validator or a scanner. Only severity 'error' caps the score."""

    model_config = ConfigDict(frozen=True)

    code: str
    severity: Literal["error", "warning"]
    message: str


class SourceString(BaseModel):
    """One en-US UI string. source_hash pins the immutable source version."""

    model_config = ConfigDict(frozen=True)

    key: str
    text: str
    context: str = ""
    max_len: int | None = None
    source_hash: str = ""

    @model_validator(mode="before")
    @classmethod
    def _fill_source_hash(cls, data: Any) -> Any:
        """Compute the source hash from the text when the caller did not supply one."""
        if isinstance(data, dict) and not data.get("source_hash"):
            return {**data, "source_hash": source_hash(data["text"])}
        return data


class Draft(BaseModel):
    """A target-locale text produced by an engine, tied to the source hash it was made from."""

    key: str
    locale: str
    text: str
    source_hash: str
    engine: str


class ScanResult(BaseModel):
    """Pass-2 small-model output: score 1-5, its own issues and an optional suggested correction."""

    score: int = Field(ge=1, le=5)
    issues: list[Issue] = Field(default_factory=list)
    correction: str | None = None


class PassResult(BaseModel):
    """One entry in an item's audit trail (pass 1 MT, pass 2 scan, pass 3 batch score)."""

    pass_no: int = Field(ge=1, le=3)
    engine: str
    score: int | None = Field(default=None, ge=1, le=5)
    issues: list[Issue] = Field(default_factory=list)
    correction: str | None = None


class BatchItem(BaseModel):
    """One string sent to the pass-3 big-model batch (score only, no rewrite)."""

    key: str
    locale: str
    source: str
    target: str
    source_locale: str = "en-US"  # the budget counts source words in the source language


class ItemResult(BaseModel):
    """Mutable pipeline state for one string and one locale."""

    source: SourceString
    locale: str
    state: ItemState = ItemState.NEW
    draft: Draft | None = None
    issues: list[Issue] = Field(default_factory=list)
    passes: list[PassResult] = Field(default_factory=list)
    return_reason: str | None = None


class Glossary(BaseModel):
    """Do-not-translate terms and preferred per-locale terms."""

    do_not_translate: list[str] = Field(default_factory=list)
    preferred: dict[str, dict[str, str]] = Field(default_factory=dict)


class GoldenItem(BaseModel):
    """One linguist-rated candidate. linguist_score is the ground truth used for calibration only."""

    key: str
    candidate: str
    linguist_score: int = Field(ge=1, le=5)
    note: str = ""
    # True: a validator error is expected for flawed items. False: a semantic defect the judge must catch.
    validator_catchable: bool


class GoldenSet(BaseModel):
    """Linguist golden set for one locale."""

    locale: str
    items: list[GoldenItem]


def load_catalog(path: Path | str = FIXTURES_DIR / "catalog_en-US.json") -> list[SourceString]:
    """Load the en-US catalog; raises ValueError on duplicate keys."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    strings = [SourceString(**row) for row in data["strings"]]
    keys = [s.key for s in strings]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate keys in catalog")
    return strings


def load_glossary(path: Path | str = FIXTURES_DIR / "glossary.json") -> Glossary:
    """Load do-not-translate and preferred terms."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return Glossary(do_not_translate=data["do_not_translate"], preferred=data["preferred"])


def load_golden(path: Path | str) -> GoldenSet:
    """Load a linguist golden set file (golden_<locale>.json)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return GoldenSet(locale=data["locale"], items=[GoldenItem(**row) for row in data["items"]])
