"""Graph wiring: plan -> (Send) check workers -> merge -> narrate -> report. Every path ends in report."""
from langgraph.graph import END, START, StateGraph

from app.graph.deps import Deps
from app.graph.merge import make_merge_node
from app.graph.narrate import make_narrate_node
from app.graph.plan import make_fanout, make_plan_node
from app.graph.report import make_report_node
from app.graph.state import DiligenceState
from app.graph.worker import make_worker_node


def build_diligence_graph(deps: Deps):
    builder = StateGraph(DiligenceState)
    builder.add_node("plan", make_plan_node(deps))
    builder.add_node("check_worker", make_worker_node(deps))
    builder.add_node("merge", make_merge_node(deps))
    builder.add_node("narrate", make_narrate_node(deps))
    builder.add_node("report", make_report_node(deps))

    builder.add_edge(START, "plan")
    builder.add_conditional_edges("plan", make_fanout(deps), ["check_worker", "report"])
    builder.add_edge("check_worker", "merge")
    builder.add_edge("merge", "narrate")
    builder.add_edge("narrate", "report")
    builder.add_edge("report", END)
    return builder.compile()
