"""Follow-up Q&A over per-user BaseStore: only after approval, only for the owner. Offline."""

import pytest
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command

from bots.nps_analyst.followup import answer_followup
from bots.nps_analyst.graph import build_graph
from bots.nps_analyst.memory import build_store, load_brief, save_brief
from tests.nps_analyst.fakes import InMemoryRunStore, RoutedFakeChat, standard_rules

FOLLOW_RULE = ("ROLE:followup", "Overall NPS was +7.5 on 40 answers.")
CONFIG = {"configurable": {"thread_id": "user-a:t1", "user_id": "user-a"}}


def finished_run(run_store: InMemoryRunStore, store: InMemoryStore) -> RoutedFakeChat:
    fake = RoutedFakeChat(rules=standard_rules() + [FOLLOW_RULE])
    graph = build_graph(fake, run_store, store=store)
    graph.invoke({"message": "Why?"}, CONFIG)
    paused = graph.invoke(Command(resume={"scenario": "house"}), CONFIG)
    digest = paused["__interrupt__"][0].value["payload"]["payload_hash"]
    graph.invoke(Command(resume={"decision": "approve", "payload_hash": digest}), CONFIG)
    return fake


def test_followup_answers_from_the_saved_brief(run_store: InMemoryRunStore) -> None:
    store = InMemoryStore()
    fake = finished_run(run_store, store)
    reply = answer_followup(fake, store, "user-a", "user-a:t1", "What was overall NPS?")
    assert reply == "Overall NPS was +7.5 on 40 answers."
    assert fake.calls[-1] == "ROLE:followup"


def test_another_user_cannot_read_the_brief(run_store: InMemoryRunStore) -> None:
    store = InMemoryStore()
    fake = finished_run(run_store, store)
    with pytest.raises(ValueError, match="no finished brief"):
        answer_followup(fake, store, "user-b", "user-a:t1", "What was overall NPS?")


def test_nothing_is_stored_before_the_approval_decision(run_store: InMemoryRunStore) -> None:
    store = InMemoryStore()
    fake = RoutedFakeChat(rules=standard_rules() + [FOLLOW_RULE])
    graph = build_graph(fake, run_store, store=store)
    graph.invoke({"message": "Why?"}, CONFIG)
    graph.invoke(Command(resume={"scenario": "house"}), CONFIG)
    with pytest.raises(ValueError, match="no finished brief"):
        answer_followup(fake, store, "user-a", "user-a:t1", "What was overall NPS?")


def test_empty_question_is_refused() -> None:
    with pytest.raises(ValueError, match="question is empty"):
        answer_followup(RoutedFakeChat(rules=[FOLLOW_RULE]), InMemoryStore(), "user-a", "t", "   ")


def test_save_and_load_are_keyed_by_user_and_thread() -> None:
    store = InMemoryStore()
    save_brief(store, "user-a", "user-a:t1", "Brief A", "RED")
    assert load_brief(store, "user-a", "user-a:t1") == {"brief": "Brief A", "alert_level": "RED"}
    assert load_brief(store, "user-b", "user-a:t1") is None
    assert load_brief(store, "user-a", "user-a:t2") is None


def test_save_refuses_an_empty_user() -> None:
    with pytest.raises(ValueError, match="user_id"):
        save_brief(InMemoryStore(), "", "t1", "x", "RED")


def test_build_store_without_url_is_in_memory() -> None:
    assert isinstance(build_store(""), InMemoryStore)
