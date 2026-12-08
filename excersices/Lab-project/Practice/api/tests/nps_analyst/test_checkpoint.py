"""Checkpointer selection (PostgreSQL-only in prod, MemorySaver offline) and resume test across graph instances."""

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from bots.nps_analyst.core.checkpoint import build_checkpointer, checkpointer_kind
from bots.nps_analyst.graph import build_graph
from bots.nps_analyst.store import make_engine
from tests.nps_analyst.fakes import InMemoryRunStore, RoutedFakeChat, standard_rules


def test_memory_is_the_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CHECKPOINTER", raising=False)
    assert checkpointer_kind() == "memory"
    assert isinstance(build_checkpointer(), MemorySaver)


@pytest.mark.parametrize("bad_kind", ["sqlite", "redis"])
def test_unknown_and_sqlite_kinds_fail_fast(monkeypatch: pytest.MonkeyPatch, bad_kind: str) -> None:
    monkeypatch.setenv("CHECKPOINTER", bad_kind)
    with pytest.raises(ValueError, match="CHECKPOINTER must be one of memory, postgres"):
        checkpointer_kind()


def test_postgres_without_url_fails_fast_before_connecting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CHECKPOINT_URL", raising=False)
    with pytest.raises(ValueError, match="CHECKPOINT_URL is not set"):
        build_checkpointer("postgres")


def test_make_engine_rejects_non_postgres_url() -> None:
    with pytest.raises(ValueError, match="DATABASE_URL must be a PostgreSQL URL"):
        make_engine("sqlite:///foo.db")


def test_resumed_thread_sees_prior_state_across_new_graph_instance(
    run_store: InMemoryRunStore,
) -> None:
    saver = MemorySaver()
    config = {"configurable": {"thread_id": "user-a:t1", "user_id": "user-a"}}
    fake = RoutedFakeChat(rules=standard_rules())

    first = build_graph(fake, run_store, checkpointer=saver)
    first.invoke({"message": "Why did NPS drop this quarter?"}, config)
    paused = first.invoke(Command(resume={"scenario": "house", "focus": "wealth clients"}), config)
    digest = paused["__interrupt__"][0].value["payload"]["payload_hash"]

    # Simulated restart: fresh compiled graph reusing the same checkpointer instance.
    second = build_graph(fake, run_store, checkpointer=saver)
    snapshot = second.get_state(config)
    assert snapshot.next == ("callback_approval",)
    assert snapshot.values["settings"]["scenario"] == "house"
    assert snapshot.values["alert"]["level"] == "RED"

    final = second.invoke(Command(resume={"decision": "approve", "payload_hash": digest}), config)
    assert "Queued 10 callbacks" in final["reply"]
    assert len(run_store.runs) == 1
