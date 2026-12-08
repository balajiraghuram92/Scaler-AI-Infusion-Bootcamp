"""Provider timeout or outage: the run raises, no fallback text is written, and nothing is saved. Offline."""

import pytest
from langgraph.types import Command

from bots.nps_analyst.graph import build_graph
from tests.nps_analyst.fakes import FailingChat, InMemoryRunStore


def cfg(thread: str) -> dict:
    return {"configurable": {"thread_id": thread, "user_id": "user-a"}}


def test_timeout_in_an_analyst_raises_and_saves_nothing(run_store: InMemoryRunStore) -> None:
    graph = build_graph(FailingChat(), run_store)
    first = graph.invoke({"message": "Why did NPS drop this quarter?"}, cfg("t-timeout"))
    assert first["__interrupt__"][0].value["kind"] == "input"
    with pytest.raises(TimeoutError):
        graph.invoke(Command(resume={"scenario": "house"}), cfg("t-timeout"))
    assert len(run_store.runs) == 0
