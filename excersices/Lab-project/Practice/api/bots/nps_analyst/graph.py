"""Wiring with fixed edges (decision D1): fan-out, fan-in, retry loop, approval gate."""

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

from bots.nps_analyst.fact_check import route_after_fact_check
from bots.nps_analyst.nodes.analysts import AnalystNodes
from bots.nps_analyst.nodes.team import TeamNodes
from bots.nps_analyst.state import NPSState
from bots.nps_analyst.store import RunStore

ANALYSTS = ["score_analyst", "voice_of_customer", "churn_risk"]


def route_after_settings(state: NPSState) -> list[str] | str:
    """Fan out to the three analysts in parallel, or end early when preflight failed."""
    if state.get("run_error"):
        return END
    return ANALYSTS


def build_graph(
    model: BaseChatModel,
    run_store: RunStore,
    writer_model: BaseChatModel | None = None,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    store: BaseStore | None = None,
):
    """Compile the fixed-edge NPS analyst StateGraph with HITL interrupts and fact-check retry."""
    analysts = AnalystNodes(model)
    store = store if store is not None else InMemoryStore()
    team = TeamNodes(model, writer_model or model, run_store, store=store)

    # LangGraph rejects a node whose name matches a state key (`settings`, `fact_check`),
    # so the nodes are named `ask_settings` and `check_facts`.
    builder = StateGraph(NPSState)
    builder.add_node("ask_settings", analysts.settings)
    builder.add_node("score_analyst", analysts.score_analyst)
    builder.add_node("voice_of_customer", analysts.voice_of_customer)
    builder.add_node("churn_risk", analysts.churn_risk)
    builder.add_node("action_planner", team.action_planner)
    builder.add_node("alert_level", team.alert_level)
    builder.add_node("report_writer", team.report_writer)
    builder.add_node("check_facts", team.fact_check_node)
    builder.add_node("callback_approval", team.callback_approval)
    builder.add_node("save_run", team.save_run)

    builder.add_edge(START, "ask_settings")
    builder.add_conditional_edges("ask_settings", route_after_settings, [*ANALYSTS, END])
    builder.add_edge(ANALYSTS, "action_planner")  # fan-in: waits for all three analysts
    builder.add_edge("action_planner", "alert_level")
    builder.add_edge("alert_level", "report_writer")
    builder.add_edge("report_writer", "check_facts")
    builder.add_conditional_edges(
        "check_facts",
        route_after_fact_check,
        {"retry": "report_writer", "ok": "callback_approval"},
    )
    builder.add_edge("callback_approval", "save_run")
    builder.add_edge("save_run", END)

    return builder.compile(checkpointer=checkpointer or MemorySaver(), store=store)
