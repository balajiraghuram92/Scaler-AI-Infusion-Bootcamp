"""Planner, alert, writer, fact check, approval gate and save. Save is the only write, and runs only after approve."""

import hashlib
import hmac
import json
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.runnables import RunnableConfig
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore
from langgraph.types import interrupt

from bots.nps_analyst import prompts
from bots.nps_analyst.alert import compute_alert
from bots.nps_analyst.core.llminfo import enquire_llm, enquire_text
from bots.nps_analyst.fact_check import expected_numbers, fact_check, route_after_fact_check
from bots.nps_analyst.memory import save_brief
from bots.nps_analyst.schemas import ActionPlan, PlanNarrative
from bots.nps_analyst.state import NPSState
from bots.nps_analyst.store import RunStore
from bots.nps_analyst.tools.guard import require_ok
from bots.nps_analyst.tools.risk import get_callback_list
from bots.nps_analyst.tools.whatif import rank_fixes


def payload_hash(response_ids: list[str]) -> str:
    """Bind approval to the exact response IDs on the card. Order-independent."""
    return hashlib.sha256(json.dumps(sorted(response_ids)).encode("utf-8")).hexdigest()


def _user_id(config: RunnableConfig) -> str:
    raw = (config.get("configurable") or {}).get("user_id")
    if not raw:
        raise RuntimeError("user_id is missing from graph config")
    return str(raw)


def _approval_card(cards: dict[str, Any], digest: str) -> dict[str, Any]:
    ids = [row["response_id"] for row in cards["rows"]]
    return {
        "kind": "approval",
        "title": "Send callback list to RM team",
        "details": [
            f"{r['response_id']} · {r['product']} · ₹{r['annual_revenue_inr']:,} · "
            f"{r['reason']} · '{r['snippet']}'"
            for r in cards["rows"]
        ],
        "total": f"₹{cards['total_lakh']} lakh across {cards['count']} customers",
        "payload": {"response_ids": ids, "payload_hash": digest},
    }


def _assumptions_note(settings: dict[str, Any]) -> str:
    """Format churn scenario, rates, and any settings warning shown above every brief."""
    rates = settings.get("rates") or {}
    note = (
        f"Assumptions: churn scenario {settings.get('scenario', 'house')} "
        f"(promoter {rates.get('promoter', 0):.0%}, passive {rates.get('passive', 0):.0%}, "
        f"detractor {rates.get('detractor', 0):.0%})."
    )
    warning = settings.get("warning")
    return f"{note} Warning: {str(warning).rstrip('.')}." if warning else note


class TeamNodes:
    def __init__(
        self,
        model: BaseChatModel,
        writer_model: BaseChatModel,
        run_store: RunStore,
        store: BaseStore | None = None,
    ) -> None:
        self.model = model
        self.writer_model = writer_model
        self.run_store = run_store
        self.store = store if store is not None else InMemoryStore()

    def action_planner(self, state: NPSState) -> dict[str, Any]:
        """Combine deterministic fix ranking + callbacks with LLM narrative explaining the order."""
        ranked = require_ok(rank_fixes(state["settings"]["rates"]))
        callbacks = require_ok(get_callback_list())
        facts = {
            "fixes_by_nps": ranked["fixes_by_nps"],
            "fixes_by_money": ranked["fixes_by_money"],
            "themes": state["voc_report"]["themes"],
        }
        narrative = enquire_llm(
            self.model,
            prompts.PLAN_SYSTEM,
            prompts.facts_block("FACTS", facts),
            PlanNarrative,
        )
        plan = ActionPlan(
            fixes_by_nps=ranked["fixes_by_nps"],
            fixes_by_money=ranked["fixes_by_money"],
            first_fix=ranked["fixes_by_nps"][0]["theme"],  # code ranking decides, never the LLM
            why=narrative.why,
            callback_ids=[row["response_id"] for row in callbacks["rows"]],
        )
        return {"action_plan": plan.model_dump()}

    def alert_level(self, state: NPSState) -> dict[str, Any]:
        """Compute deterministic RED/AMBER/GREEN alert from score_report metrics."""
        score = state["score_report"]
        scored = [m for m in score["monthly"] if m["nps"] is not None]
        latest = scored[-1]["nps"] if scored else None
        alert = compute_alert(score["overall_nps"], score["change_first_to_last"], latest)
        return {"alert": alert.model_dump()}

    def report_writer(self, state: NPSState) -> dict[str, Any]:
        """Draft or revise the executive Markdown brief from pre-computed reports and any audit failures."""
        attempts = int(state.get("writer_attempts", 0)) + 1
        failures = (state.get("fact_check") or {}).get("failures", [])
        reports = {
            "score": state["score_report"],
            "voice_of_customer": state["voc_report"],
            "churn": state["churn_report"],
            "action_plan": state["action_plan"],
        }
        user = prompts.writer_user(
            state.get("message", ""),
            state["settings"].get("focus", ""),
            expected_numbers(state),
            state["alert"],
            reports,
            failures,
        )
        brief = enquire_text(self.writer_model, prompts.WRITER_SYSTEM, user)
        return {"brief": brief, "writer_attempts": attempts}

    def fact_check_node(self, state: NPSState) -> dict[str, Any]:
        """Audit the drafted brief; attach reply only when passed or retry budget is exhausted."""
        result = fact_check(state.get("brief", ""), expected_numbers(state)).model_dump()
        update: dict[str, Any] = {"fact_check": result}
        note = _assumptions_note(state.get("settings") or {})
        if result["passed"]:
            update["reply"] = f"{note}\n\n{state['brief']}"
        elif route_after_fact_check({**state, "fact_check": result}) == "ok":
            banner = "⚠️ Fact check failed: " + "; ".join(result["failures"])
            update["reply"] = f"{banner}\n\n{note}\n\n{state['brief']}"
        return update  # on retry, leave reply unset so drafts are not surfaced early

    def callback_approval(self, state: NPSState) -> dict[str, Any]:
        """Pause for human approval on the RM callback list and verify payload_hash via constant-time compare."""
        cards = require_ok(get_callback_list())
        digest = payload_hash([row["response_id"] for row in cards["rows"]])
        answer = interrupt(_approval_card(cards, digest))
        answer = answer if isinstance(answer, dict) else {}
        if answer.get("decision") != "approve":
            return {"approved": False, "approval_status": "rejected", "approval_hash": digest, "callbacks": []}
        if not hmac.compare_digest(str(answer.get("payload_hash", "")), digest):
            return {"approved": False, "approval_status": "stale", "approval_hash": digest, "callbacks": []}
        return {
            "approved": True,
            "approval_status": "approved",
            "approval_hash": digest,
            "callbacks": cards["rows"],
        }

    def save_run(self, state: NPSState, config: RunnableConfig) -> dict[str, Any]:
        """Persist the run and queued callbacks in one transaction only after verified human approval."""
        if not state.get("approved"):
            note = (
                "Okay, nothing was sent or saved."
                if state.get("approval_status") == "rejected"
                else "The callback list changed after review, so nothing was sent or saved."
            )
            return {"reply": f"{state.get('reply', '')}\n\n{note}".strip()}
        user_id = _user_id(config)
        thread_id = str((config.get("configurable") or {}).get("thread_id", ""))
        run = {
            "settings": state["settings"],
            "metrics": {
                "overall_nps": state["score_report"]["overall_nps"],
                "total_at_risk_lakh": state["churn_report"]["total_at_risk_lakh"],
                "callbacks": len(state["callbacks"]),
            },
            "alert_level": state["alert"]["level"],
            "brief": state.get("brief", ""),
            "fact_check_passed": bool(state.get("fact_check", {}).get("passed")),
            "approval_hash": state["approval_hash"],
        }
        callbacks = [
            {
                "response_id": r["response_id"],
                "product": r["product"],
                "annual_revenue_inr": r["annual_revenue_inr"],
                "reason": r["reason"],
                "status": "queued",
            }
            for r in state["callbacks"]
        ]
        run_id = self.run_store.persist_run(
            user_id=user_id,
            thread_id=thread_id,
            run=run,
            callbacks=callbacks,
        )
        save_brief(self.store, user_id, thread_id, run["brief"], run["alert_level"])
        return {"reply": f"{state.get('reply', '')}\n\nQueued {len(callbacks)} callbacks for the RM team (run {run_id})."}
