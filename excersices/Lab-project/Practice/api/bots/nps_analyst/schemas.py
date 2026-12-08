"""Pydantic contracts. Numbers are filled by code; *Narrative models are the only LLM output."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class RunSettings(BaseModel):
    scenario: Literal["house", "pessimistic"] = "house"
    focus: str = Field(default="", max_length=200)


# ---- LLM outputs (JSON text, parsed with model_validate) ----

class ScoreNarrative(BaseModel):
    summary: str = Field(description="Two sentences on how bad NPS is. Use only the numbers given in FACTS.")


class VocNarrative(BaseModel):
    root_causes: list[str] = Field(description="Up to three short root-cause phrases from the themes.")
    summary: str = Field(description="Two sentences on why detractors are unhappy.")


class ChurnNarrative(BaseModel):
    loud_vs_costly: str = Field(description="One sentence: where the loud complaints differ from the money.")
    summary: str = Field(description="Two sentences on money at risk and data-quality flags.")


class PlanNarrative(BaseModel):
    why: str = Field(description="Two sentences explaining the ranked fixes in FACTS. Do not change the order.")


# ---- Typed reports built by the nodes (facts from code + narrative from LLM) ----

class ScoreReport(BaseModel):
    overall_nps: float | None
    moe_95: float | None
    n: int
    low_sample: bool
    monthly: list[dict[str, Any]]
    change_first_to_last: float | None
    worst_month: str | None
    drill_down: list[dict[str, Any]] = []
    summary: str = ""


class VocReport(BaseModel):
    group: str
    n: int
    themes: list[dict[str, Any]]
    root_causes: list[str] = []
    summary: str = ""


class ChurnReport(BaseModel):
    total_at_risk_lakh: float
    by_product: list[dict[str, Any]]
    by_group: list[dict[str, Any]]
    data_quality_flags: list[dict[str, Any]]
    nps_if_low_scores_meant_10: float | None
    assumptions: dict[str, float]
    nps_by_product: list[dict[str, Any]] = []
    risk_verdict: str = ""
    loud_vs_costly: str = ""
    summary: str = ""


class ActionPlan(BaseModel):
    fixes_by_nps: list[dict[str, Any]]
    fixes_by_money: list[dict[str, Any]]
    first_fix: str = ""
    why: str = ""
    callback_ids: list[str] = []


class Alert(BaseModel):
    level: Literal["RED", "AMBER", "GREEN"]
    reasons: list[str]


class FactCheckResult(BaseModel):
    passed: bool
    failures: list[str]
    checked: int
