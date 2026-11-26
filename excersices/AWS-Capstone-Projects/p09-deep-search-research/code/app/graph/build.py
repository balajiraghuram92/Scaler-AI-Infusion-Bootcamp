"""Graph wiring: plan -> (Send) search workers -> collect -> write -> finalize. Every path ends in finalize."""
from langgraph.graph import END, START, StateGraph

from app.graph.collect import make_collect_node, route_after_collect
from app.graph.deps import Deps
from app.graph.finalize import make_finalize_node
from app.graph.plan import make_fanout, make_plan_node
from app.graph.state import ResearchState
from app.graph.workers import make_worker_node
from app.graph.write import make_write_node


def build_research_graph(deps: Deps):
    builder = StateGraph(ResearchState)
    builder.add_node("plan", make_plan_node(deps))
    builder.add_node("search_worker", make_worker_node(deps))
    builder.add_node("collect", make_collect_node(deps))
    builder.add_node("write", make_write_node(deps))
    builder.add_node("finalize", make_finalize_node(deps))

    builder.add_edge(START, "plan")
    builder.add_conditional_edges("plan", make_fanout(deps), ["search_worker", "finalize"])
    builder.add_edge("search_worker", "collect")
    builder.add_conditional_edges("collect", route_after_collect, ["write", "finalize"])
    builder.add_edge("write", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile()
