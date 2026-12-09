"""Pydantic contracts, data loader, and JSON parsing helpers for investment_committee."""

import json
from decimal import Decimal
from pathlib import Path
from typing import Literal, TypeVar

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field, ValidationError

from core.llminfo import extract_text

DATA_PATH = Path(__file__).resolve().parent / "data" / "companies.json"

M = TypeVar("M", bound=BaseModel)


class CitationError(ValueError):
    """Raised when an argument or verdict cites no fact_id or an unknown fact_id."""


class LLMOutputError(ValueError):
    """Raised when model JSON cannot be parsed into the target schema."""


class Fact(BaseModel):
    fact_id: str
    text: str


class Company(BaseModel):
    company_id: str
    name: str
    sector: str
    volatility_pct: Decimal
    avg_daily_value_cr: Decimal
    facts: list[Fact] = Field(min_length=1)


class Point(BaseModel):
    text: str
    fact_ids: list[str] = Field(default_factory=list)


class Argument(BaseModel):
    points: list[Point] = Field(min_length=1)


class CommitteeChairVerdict(BaseModel):
    decision: Literal["BUY", "PASS"]
    confidence: int = Field(ge=0, le=100)
    rationale: str
    cited_fact_ids: list[str] = Field(default_factory=list)


class Critique(BaseModel):
    weakest_claim: str
    fact_ids: list[str] = Field(default_factory=list)


class JudgeReply(BaseModel):
    verdict: Literal["BUY", "HOLD", "SELL"]
    rationale: str
    cited_fact_ids: list[str] = Field(default_factory=list)


class RiskReport(BaseModel):
    passed: bool
    breaches: list[str]


def load_companies(path: Path = DATA_PATH) -> dict[str, Company]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {item["company_id"]: Company.model_validate(item) for item in raw["companies"]}


def check_cited(label: str, cited: str | None, known: set[str]) -> str:
    if cited is None or not str(cited).strip():
        raise CitationError(f"{label}: no citation")
    if cited not in known:
        raise CitationError(f"{label}: cites unknown id {cited!r}")
    return cited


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
    raw = extract_text(llm.invoke(prompt).content)
    return parse_model(raw, model)
