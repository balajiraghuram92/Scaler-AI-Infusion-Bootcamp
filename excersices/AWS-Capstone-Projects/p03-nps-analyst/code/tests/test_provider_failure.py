"""Provider timeout or outage: the run raises, no fallback text is written, and nothing is saved. Offline."""

import pytest
from langgraph.types import Command
from sqlalchemy import func, select

from app.graph import build_graph
from app.store import NpsRun
from tests.fakes import FailingChat


def cfg(thread: str) -> dict:
    return {"configurable": {"thread_id": thread, "user_id": "user-a"}}


def test_timeout_in_an_analyst_raises_and_saves_nothing(sessions):
    graph = build_graph(FailingChat(), sessions)
    first = graph.invoke({"message": "Why did NPS drop this quarter?"}, cfg("t-timeout"))
    assert first["__interrupt__"][0].value["kind"] == "input"  # the settings card comes first, no model call yet
    with pytest.raises(TimeoutError):
        graph.invoke(Command(resume={"scenario": "house"}), cfg("t-timeout"))
    with sessions() as session:
        assert session.scalar(select(func.count()).select_from(NpsRun)) == 0
