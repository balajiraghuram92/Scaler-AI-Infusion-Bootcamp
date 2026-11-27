"""The five analysts (P9 added the news lens). One runner, five specs: compute in Python, set the stance by rule,
get the narrative from the LLM.

Failure isolation: any error in one analyst becomes its own error report. The other analysts are unaffected.
"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from langchain_core.language_models import BaseChatModel

from app.budget import RunBudget
from app.metrics import growth_metrics, news_lens, ratio_metrics, risk_metrics, valuation_metrics
from app.narrative import LLMAnalystJSON, ask_json
from app.numbercheck import allowed_values, unmatched
from app.prompts import ANALYST_JSON_SHAPE, analyst_user_prompt, system_prompt
from app.reports import AnalystReport
from app.retry import backoff_delays
from app.risk import STRESS_REVENUE_FALL
from app.schemas import CompanyFinancials
from app.stance import growth_stance, ratio_stance, risk_stance, sentiment_stance, valuation_stance
from app.state import AnalysisState

Sleep = Callable[[float], Awaitable[None]]

Metrics = dict[str, Decimal]
MAX_ATTEMPTS = 2  # first call plus one retry (27 Nov open-items pass; DESIGN section 12, item 4)


@dataclass(frozen=True)
class AnalystSpec:
    role: str  # also the graph node name and the key the scripted test model routes on
    title: str
    instructions: str
    compute: Callable[[CompanyFinancials], Metrics]
    stance: Callable[[Metrics], str]


ANALYSTS: tuple[AnalystSpec, ...] = (
    AnalystSpec(
        "ratio_analyst", "Ratio Analyst",
        "Explain margins and return on equity for the latest year.",
        ratio_metrics, ratio_stance,
    ),
    AnalystSpec(
        "growth_analyst", "Growth Analyst",
        "Explain revenue and earnings growth across the fiscal years given.",
        growth_metrics, growth_stance,
    ),
    AnalystSpec(
        "valuation_analyst", "Valuation Analyst",
        "Explain the DCF value per share (bear, base and bull), the peer premium, and what the price pays "
        "for earnings, cash flow and book value. Quote the DCF inputs and their reasons exactly as given.",
        valuation_metrics, valuation_stance,
    ),
    AnalystSpec(
        "risk_quality_analyst", "Risk and Quality Analyst",
        "Explain leverage, interest cover, the 20% revenue stress test and how well profit turns into cash.",
        risk_metrics, risk_stance,
    ),
    AnalystSpec(
        "news_sentiment_analyst", "News and Sentiment Analyst",
        "Explain the tone of the headlines (average score given), the main themes, and any risk headlines. "
        "Name the headlines you rely on.",
        news_lens, sentiment_stance,
    ),
)


async def analyst_report(
    spec: AnalystSpec,
    state: AnalysisState,
    llm: BaseChatModel,
    budget: RunBudget | None = None,
    sleep: Sleep = asyncio.sleep,
) -> AnalystReport:
    if state.get("input_error"):
        return AnalystReport.failed(spec.role, spec.title, str(state["input_error"]))
    financials = state["financials"]
    if financials is None:
        return AnalystReport.failed(spec.role, spec.title, "no financials to analyse")
    try:
        metrics = spec.compute(financials)
        stance = spec.stance(metrics)
    except (ValueError, ArithmeticError) as exc:
        return AnalystReport.failed(spec.role, spec.title, f"cannot compute: {exc}")
    user = analyst_user_prompt(financials.name, metrics, stance)
    allowed = allowed_values(metrics, [y.fiscal_year for y in financials.years], [STRESS_REVENUE_FALL * 100])
    problem = "narrative not requested"
    pauses = backoff_delays(MAX_ATTEMPTS)
    for attempt in range(MAX_ATTEMPTS):  # one retry: a provider error, a bad JSON reply, or a number the metrics do not hold
        if attempt:
            await sleep(pauses[attempt - 1])  # exponential backoff: 1 s, then 2 s (app/retry.py)
        try:
            narrative = await ask_json(
                llm,
                system_prompt(spec.role, spec.instructions, ANALYST_JSON_SHAPE),
                user,
                LLMAnalystJSON,
                budget,
            )
        except Exception as exc:  # one provider or parse failure must not stop the other analysts
            problem = f"narrative failed: {type(exc).__name__}: {exc}"
            continue
        missed = unmatched(" ".join([narrative.narrative, *narrative.key_points]), allowed)
        if not missed:
            return AnalystReport(
                role=spec.role,
                title=spec.title,
                status="ok",
                stance=stance,
                metrics=metrics,
                narrative=narrative.narrative,
                key_points=narrative.key_points,
            )
        problem = f"narrative number not in the metrics: {', '.join(missed)}"
    return AnalystReport.failed(spec.role, spec.title, problem)


def analyst_node(
    spec: AnalystSpec, llm: BaseChatModel, budget: RunBudget | None = None
) -> Callable[[AnalysisState], Awaitable[dict[str, Any]]]:
    async def node(state: AnalysisState) -> dict[str, Any]:
        return {"reports": [await analyst_report(spec, state, llm, budget)]}

    return node
