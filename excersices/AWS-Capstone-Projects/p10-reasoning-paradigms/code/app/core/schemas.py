"""Typed contracts (Pydantic v2). The answer key lives in Fixture and AnswerKey only, never in Task."""

from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

Call = Literal["Overweight", "Neutral", "Underweight"]
Guidance = Literal["raised", "maintained", "cut"]


class Company(BaseModel):
    company_id: str
    name: str
    eps_actual: Decimal
    eps_consensus: Decimal
    guidance: Guidance
    note: str


class AnswerKey(BaseModel):
    ranking: list[list[str]]  # tie groups, best surprise first
    calls: dict[str, Call]


class Fixture(BaseModel):
    fictional: bool
    label: str
    question: str
    policy: str
    companies: list[Company]
    answer_key: AnswerKey


class Task(BaseModel):
    """What every paradigm sees. There is no answer key on this model, on purpose."""

    question: str
    policy: str
    companies: list[Company]


class DeskAnswer(BaseModel):
    ranking: list[str]
    calls: dict[str, Call]

    @field_validator("calls", mode="before")
    @classmethod
    def _normalise_calls(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {str(k).strip(): str(v).strip().capitalize() for k, v in value.items()}
        return value


class Result(BaseModel):
    paradigm: str
    answer: DeskAnswer | None = None
    steps: list[str] = Field(default_factory=list)
    llm_calls: int = 0
    input_tokens_estimate: int = 0
    output_tokens_estimate: int = 0
    latency_ms: float = 0.0


class Score(BaseModel):
    ranking: float
    calls: float
    total: float
    notes: list[str] = Field(default_factory=list)
