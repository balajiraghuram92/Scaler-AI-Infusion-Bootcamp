"""Phase 0 minimal one-node LangGraph scaffold."""

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.state import NPSState


def hello(state: NPSState) -> dict[str, str]:
    """Return a partial state update with only the changed key."""
    return {"reply": "NPS analyst ready"}


def build_graph():
    """Compile a one-node StateGraph backed by an in-memory checkpointer."""
    builder = StateGraph(NPSState)
    builder.add_node("hello", hello)
    builder.add_edge(START, "hello")
    builder.add_edge("hello", END)
    return builder.compile(checkpointer=MemorySaver())
