"""Wire the KYC LangGraph: intake -> rules -> rationale -> decide, then human_review only for refer."""
from datetime import date
from typing import Any

from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from app.kyc.nodes import make_nodes
from app.kyc.state import KycState


def route_after_decide(state: KycState) -> str:
    return "human_review" if state["decision"]["decision"] == "refer" else END


def build_kyc_graph(
    *,
    llm: BaseChatModel,
    sanctions: list[dict[str, Any]],
    as_of: date,
    checkpointer: BaseCheckpointSaver | None = None,
):
    builder = StateGraph(KycState)
    for name, node in make_nodes(llm=llm, sanctions=sanctions, as_of=as_of).items():
        builder.add_node(name, node)
    builder.add_edge(START, "intake")
    builder.add_edge("intake", "rules")
    builder.add_edge("rules", "llm_rationale")
    builder.add_edge("llm_rationale", "decide")
    builder.add_conditional_edges("decide", route_after_decide, {"human_review": "human_review", END: END})
    builder.add_edge("human_review", END)
    return builder.compile(checkpointer=checkpointer)
