"""Portfolio manager (synthesis). Python counts the stances, sets the verdict and the rating. The LLM writes the thesis only.

P10: the rating (five levels) and the labels come from verdicts.py and are issued only for a complete view.
"""

from collections.abc import Awaitable, Callable
from typing import Any

from langchain_core.language_models import BaseChatModel

from app.analysts import ANALYSTS
from app.narrative import LLMSynthesisJSON, ask_json
from app.prompts import SYNTHESIS_JSON_SHAPE, synthesis_user_prompt, system_prompt
from app.reports import PortfolioView
from app.state import AnalysisState

PM_ROLE = "portfolio_manager"
PM_INSTRUCTIONS = (
    "Write the thesis across the five analyst reports. Weigh the stances and the rating as given. "
    "Name the analysts you rely on. Do not invent a new stance, label, rating or number."
)
ORDER = {spec.role: index for index, spec in enumerate(ANALYSTS)}
POINTS = {"positive": 1, "neutral": 0, "negative": -1}


def verdict_for(score: int, complete: bool) -> str:
    if not complete:
        return "incomplete"
    if score >= 2:
        return "constructive"
    if score <= -2:
        return "cautious"
    return "mixed"


def portfolio_manager_node(llm: BaseChatModel) -> Callable[[AnalysisState], Awaitable[dict[str, Any]]]:
    async def node(state: AnalysisState) -> dict[str, Any]:
        from app.verdicts import labels_from_reports, rating_from  # P10 module, imported here

        reports = sorted(state.get("reports", []), key=lambda r: ORDER.get(r.role, len(ORDER)))
        ok = [r for r in reports if r.status == "ok"]
        score = sum(POINTS.get(r.stance or "", 0) for r in ok)
        complete = len(ok) == len(ANALYSTS)
        company, ticker = _labels(state)
        verdict = verdict_for(score, complete)
        labels = labels_from_reports({r.role: r for r in ok})
        rating = rating_from(labels, complete)
        base: dict[str, Any] = {
            "ticker": ticker,
            "company": company,
            "verdict": verdict,
            "score": score,
            "complete": complete,
            "reports": reports,
            "rating": rating,
            **labels,
        }
        if not ok:  # nothing to synthesise: no LLM call
            return {"portfolio": PortfolioView(**base)}
        user = synthesis_user_prompt(company, verdict, score, reports, rating)
        try:
            out = await ask_json(
                llm, system_prompt(PM_ROLE, PM_INSTRUCTIONS, SYNTHESIS_JSON_SHAPE), user, LLMSynthesisJSON
            )
        except Exception as exc:  # keep the rule-based view if the thesis call fails
            return {"portfolio": PortfolioView(**base, pm_error=f"{type(exc).__name__}: {exc}")}
        return {
            "portfolio": PortfolioView(
                **base,
                thesis=out.thesis,
                what_would_change_our_mind=out.what_would_change_our_mind,
            )
        }

    return node


def _labels(state: AnalysisState) -> tuple[str, str]:
    financials = state.get("financials")
    if financials is None:
        return ("unknown company", "n/a")
    return (financials.name, financials.ticker)
