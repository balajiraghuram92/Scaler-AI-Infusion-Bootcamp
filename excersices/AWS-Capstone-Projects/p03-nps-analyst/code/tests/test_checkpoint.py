"""Checkpointer selection (CHECKPOINTER) and the resume test: a new graph on the same saved file sees the prior state.

Offline: memory and SQLite in tmp_path. Postgres is only checked for its fail-fast message, not connected.
"""

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from sqlalchemy import func, select

from app.core.checkpoint import build_checkpointer, checkpointer_kind
from app.graph import build_graph
from app.store import NpsRun
from tests.fakes import RoutedFakeChat, standard_rules


def test_memory_is_the_default(monkeypatch):
    monkeypatch.delenv("CHECKPOINTER", raising=False)
    assert checkpointer_kind() == "memory"
    assert isinstance(build_checkpointer(), MemorySaver)


def test_unknown_kind_fails_fast(monkeypatch):
    monkeypatch.setenv("CHECKPOINTER", "redis")
    with pytest.raises(ValueError, match="CHECKPOINTER must be one of memory, sqlite, postgres"):
        checkpointer_kind()


def test_postgres_without_url_fails_fast_before_connecting(monkeypatch):
    monkeypatch.delenv("CHECKPOINT_URL", raising=False)
    with pytest.raises(ValueError, match="CHECKPOINT_URL is not set"):
        build_checkpointer("postgres")


def test_sqlite_without_path_fails_fast(monkeypatch):
    monkeypatch.delenv("CHECKPOINT_PATH", raising=False)
    with pytest.raises(ValueError, match="CHECKPOINT_PATH is not set"):
        build_checkpointer("sqlite")


def test_sqlite_saver_is_built_on_the_given_file(tmp_path):
    from langgraph.checkpoint.sqlite import SqliteSaver

    saver = build_checkpointer("sqlite", sqlite_path=str(tmp_path / "cp.sqlite"))
    assert isinstance(saver, SqliteSaver)
    assert (tmp_path / "cp.sqlite").exists()


def test_resumed_thread_sees_prior_state(tmp_path, sessions):
    path = str(tmp_path / "checkpoints.sqlite")
    config = {"configurable": {"thread_id": "user-a:t1", "user_id": "user-a"}}
    fake = RoutedFakeChat(rules=standard_rules())

    first = build_graph(fake, sessions, checkpointer=build_checkpointer("sqlite", sqlite_path=path))
    first.invoke({"message": "Why did NPS drop this quarter?"}, config)
    paused = first.invoke(Command(resume={"scenario": "house", "focus": "wealth clients"}), config)
    digest = paused["__interrupt__"][0].value["payload"]["payload_hash"]

    # Simulated restart: a new graph and a new saver on the same file. Nothing is kept in memory.
    second = build_graph(fake, sessions, checkpointer=build_checkpointer("sqlite", sqlite_path=path))
    snapshot = second.get_state(config)
    assert snapshot.next == ("callback_approval",)
    assert snapshot.values["settings"]["scenario"] == "house"
    assert snapshot.values["alert"]["level"] == "RED"

    final = second.invoke(Command(resume={"decision": "approve", "payload_hash": digest}), config)
    assert "Queued 10 callbacks" in final["reply"]
    with sessions() as session:
        assert int(session.scalar(select(func.count()).select_from(NpsRun))) == 1
