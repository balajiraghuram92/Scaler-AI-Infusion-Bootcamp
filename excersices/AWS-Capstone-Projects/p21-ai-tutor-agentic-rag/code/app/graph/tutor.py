"""Graph assembly and thread scoping.

Thread keys are "<user_id>/<client thread id>". Two users who pick the same thread id get
two different checkpoints. The user prefix comes from the header, never from the client.
"""

import re

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.graph import answer, nodes
from app.graph.nodes import Deps
from app.graph.state import TutorState

USER_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def scoped_thread_id(user_id: str, client_thread_id: str) -> str:
    """Prefix a client thread id with the user. '/' is never allowed in a user id."""
    if not USER_ID_RE.fullmatch(user_id):
        raise ValueError("user_id has an invalid format")
    if not client_thread_id:
        raise ValueError("thread id is empty")
    return f"{user_id}/{client_thread_id}"


def build_tutor_graph(deps: Deps, checkpointer: BaseCheckpointSaver | None = None):
    """route -> search -> grade -> (answer | rewrite -> search | refuse); answer -> cite_check."""
    builder = StateGraph(TutorState)
    builder.add_node("route", nodes.route)
    builder.add_node("search", nodes.make_search(deps))
    builder.add_node("grade", nodes.grade)
    builder.add_node("rewrite", nodes.make_rewrite(deps))
    builder.add_node("answer", answer.make_answer(deps))
    builder.add_node("cite_check", answer.cite_check)
    builder.add_node("refuse", nodes.refuse)

    builder.add_edge(START, "route")
    builder.add_conditional_edges(
        "route", nodes.route_after_route, {"search": "search", "refuse": "refuse"}
    )
    builder.add_edge("search", "grade")
    builder.add_conditional_edges(
        "grade",
        nodes.route_after_grade,
        {"answer": "answer", "rewrite": "rewrite", "refuse": "refuse"},
    )
    builder.add_edge("rewrite", "search")
    builder.add_edge("answer", "cite_check")
    builder.add_conditional_edges(
        "cite_check",
        answer.route_after_cite_check,
        {"finish": END, "answer": "answer", "refuse": "refuse"},
    )
    builder.add_edge("refuse", END)

    if checkpointer is None:
        # v1 limit: MemorySaver lives in this process and is lost on restart (DESIGN section 12, item 1).
        checkpointer = MemorySaver()
    return builder.compile(checkpointer=checkpointer)
