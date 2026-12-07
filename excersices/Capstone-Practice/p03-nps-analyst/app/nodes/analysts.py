"""Analyst nodes. Facts come from deterministic tools; the LLM writes narrative JSON only."""

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel

from app import prompts
from app.core.llminfo import enquire_llm
from app.schemas import ScoreNarrative, ScoreReport
from app.state import NPSState
from app.tools.guard import require_ok
from app.tools.survey import get_nps_by_segment, get_nps_overview


class AnalystNodes:
    def __init__(self, model: BaseChatModel) -> None:
        self.model = model

    def score_analyst(self, state: NPSState) -> dict[str, Any]:
        """Compute NPS trend + worst-month segment drill-down, then ask the LLM for narrative only."""
        overview = require_ok(get_nps_overview())
        monthly = overview["monthly"]
        scored = [m for m in monthly if m["nps"] is not None]
        worst = min(scored, key=lambda m: m["nps"]) if scored else None
        drill: list[dict[str, Any]] = []
        if worst is not None:
            for column in ("channel", "product"):
                drill.append(require_ok(get_nps_by_segment(column, month=worst["month"])))
        facts = {
            "overall": {k: overview[k] for k in ("n", "nps", "moe_95", "low_sample")},
            "monthly": monthly,
            "change_first_to_last": overview["change_first_to_last"],
            "worst_month": worst["month"] if worst else None,
            "drill_down": drill,
        }
        narrative = enquire_llm(
            self.model,
            prompts.SCORE_SYSTEM,
            prompts.facts_block("FACTS", facts),
            ScoreNarrative,
        )
        report = ScoreReport(
            overall_nps=overview["nps"],
            moe_95=overview["moe_95"],
            n=overview["n"],
            low_sample=overview["low_sample"],
            monthly=monthly,
            change_first_to_last=overview["change_first_to_last"],
            worst_month=worst["month"] if worst else None,
            drill_down=drill,
            summary=narrative.summary,
        )
        return {"score_report": report.model_dump()}
