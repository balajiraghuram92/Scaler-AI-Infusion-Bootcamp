"""Settings card and the three parallel analysts. Facts come from code; the LLM writes narrative only."""

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.types import interrupt
from pydantic import ValidationError

from bots.nps_analyst import config, prompts
from bots.nps_analyst.alert import churn_verdict
from bots.nps_analyst.core.llminfo import enquire_llm
from bots.nps_analyst.schemas import (
    ChurnNarrative,
    ChurnReport,
    RunSettings,
    ScoreNarrative,
    ScoreReport,
    VocNarrative,
    VocReport,
)
from bots.nps_analyst.state import NPSState
from bots.nps_analyst.tools.guard import require_ok
from bots.nps_analyst.tools.risk import find_score_comment_mismatches, get_revenue_at_risk
from bots.nps_analyst.tools.survey import get_nps_by_segment, get_nps_overview
from bots.nps_analyst.tools.themes import get_comment_themes


def settings_card() -> dict[str, Any]:
    """Build the HITL input card asking for churn scenario and optional leadership focus."""
    return {
        "kind": "input",
        "title": "Run settings",
        "prompt": "Pick the churn scenario. Skip uses the house defaults.",
        "fields": [
            {
                "name": "scenario",
                "label": "Churn scenario",
                "type": "select",
                "options": sorted(config.CHURN_SCENARIOS),
            },
            {
                "name": "focus",
                "label": "Anything leadership asked about?",
                "type": "text",
                "placeholder": "e.g. wealth clients",
            },
        ],
        "allow_skip": True,
    }


def parse_settings(answer: Any) -> tuple[RunSettings, str | None]:
    """Skip or a non-dict answer gives defaults. Invalid values give defaults plus a warning."""
    if not isinstance(answer, dict) or answer.get("action") == "skip":
        return RunSettings(), None
    try:
        return RunSettings.model_validate(answer), None
    except ValidationError as exc:
        return RunSettings(), f"invalid settings, house defaults used: {exc.errors()[0]['msg']}"


class AnalystNodes:
    def __init__(self, model: BaseChatModel) -> None:
        self.model = model

    def settings(self, state: NPSState) -> dict[str, Any]:
        """Pre-check survey availability before pausing on HITL settings input."""
        preflight = get_nps_overview()
        if "error" in preflight:
            return {
                "run_error": preflight["error"],
                "reply": f"I cannot run the NPS analysis: {preflight['error']}",
            }
        answer = interrupt(settings_card())
        chosen, warning = parse_settings(answer)
        return {
            "settings": {
                "scenario": chosen.scenario,
                "focus": chosen.focus,
                "rates": dict(config.CHURN_SCENARIOS[chosen.scenario]),
                "warning": warning,
            }
        }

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

    def voice_of_customer(self, state: NPSState) -> dict[str, Any]:
        """Extract detractor themes in Python and ask the LLM for root causes and summary."""
        voc = require_ok(get_comment_themes(group="detractor", top_n=5))
        narrative = enquire_llm(
            self.model,
            prompts.VOC_SYSTEM,
            prompts.facts_block("FACTS", voc),
            VocNarrative,
        )
        report = VocReport(
            group=voc["group"],
            n=voc["n"],
            themes=voc["themes"],
            root_causes=narrative.root_causes,
            summary=narrative.summary,
        )
        return {"voc_report": report.model_dump()}

    def churn_risk(self, state: NPSState) -> dict[str, Any]:
        """Compute revenue at risk, mismatches, and product NPS in Python; LLM compares loud vs costly."""
        rates = state["settings"]["rates"]  # assumptions come from settings, never from the LLM
        risk = require_ok(get_revenue_at_risk(rates))
        flags = require_ok(find_score_comment_mismatches())
        nps_by_product = require_ok(get_nps_by_segment("product"))["segments"]
        verdict = churn_verdict(risk["total_at_risk_lakh"], risk["total_revenue_lakh"])
        facts = {
            "total_at_risk_lakh": risk["total_at_risk_lakh"],
            "risk_verdict": verdict,
            "by_product": risk["by_segment"],
            "by_group": risk["by_group"],
            "assumptions": risk["assumptions"],
            "nps_by_product": nps_by_product,
            "data_quality_flags": flags["rows"],
            "flag_count": flags["count"],
            "nps_if_low_scores_meant_10": flags["nps_if_low_scores_meant_10"],
        }
        narrative = enquire_llm(
            self.model,
            prompts.CHURN_SYSTEM,
            prompts.facts_block("FACTS", facts),
            ChurnNarrative,
        )
        report = ChurnReport(
            total_at_risk_lakh=risk["total_at_risk_lakh"],
            by_product=risk["by_segment"],
            by_group=risk["by_group"],
            data_quality_flags=flags["rows"],
            nps_if_low_scores_meant_10=flags["nps_if_low_scores_meant_10"],
            assumptions=risk["assumptions"],
            nps_by_product=nps_by_product,
            risk_verdict=verdict,
            loud_vs_costly=narrative.loud_vs_costly,
            summary=narrative.summary,
        )
        return {"churn_report": report.model_dump()}
