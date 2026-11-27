"""Follow-up Q&A (N7) over the per-user BaseStore: only after approval, only for the owner. Offline.

Keys are ("briefs", user_id) and the thread id. InMemoryStore stands in for the Postgres store.
"""

import pytest
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command

from app.followup import answer_followup
from app.graph import build_graph
from app.memory import build_store, load_brief, save_brief
from tests.fakes import RoutedFakeChat, standard_rules

FOLLOW_RULE = ("ROLE:followup", "Overall NPS was +7.5 on 40 answers.")
CONFIG = {"configurable": {"thread_id": "user-a:t1", "user_id": "user-a"}}


def finished_run(sessions, store):
    fake = RoutedFakeChat(rules=standard_rules() + [FOLLOW_RULE])
    graph = build_graph(fake, sessions, store=store)
    graph.invoke({"message": "Why?"}, CONFIG)
    paused = graph.invoke(Command(resume={"scenario": "house"}), CONFIG)
    digest = paused["__interrupt__"][0].value["payload"]["payload_hash"]
    graph.invoke(Command(resume={"decision": "approve", "payload_hash": digest}), CONFIG)
    return fake


def test_followup_answers_from_the_saved_brief(sessions):
    store = InMemoryStore()
    fake = finished_run(sessions, store)
    reply = answer_followup(fake, store, "user-a", "user-a:t1", "What was overall NPS?")
    assert reply == "Overall NPS was +7.5 on 40 answers."
    assert fake.calls[-1] == "ROLE:followup"


def test_another_user_cannot_read_the_brief(sessions):
    store = InMemoryStore()
    fake = finished_run(sessions, store)
    with pytest.raises(ValueError, match="no finished brief"):
        answer_followup(fake, store, "user-b", "user-a:t1", "What was overall NPS?")


def test_nothing_is_stored_before_the_approval_decision(sessions):
    store = InMemoryStore()
    fake = RoutedFakeChat(rules=standard_rules() + [FOLLOW_RULE])
    graph = build_graph(fake, sessions, store=store)
    graph.invoke({"message": "Why?"}, CONFIG)
    graph.invoke(Command(resume={"scenario": "house"}), CONFIG)  # now paused at the approval card
    with pytest.raises(ValueError, match="no finished brief"):
        answer_followup(fake, store, "user-a", "user-a:t1", "What was overall NPS?")


def test_empty_question_is_refused(sessions):
    with pytest.raises(ValueError, match="question is empty"):
        answer_followup(RoutedFakeChat(rules=[FOLLOW_RULE]), InMemoryStore(), "user-a", "t", "   ")


def test_save_and_load_are_keyed_by_user_and_thread():
    store = InMemoryStore()
    save_brief(store, "user-a", "user-a:t1", "Brief A", "RED")
    assert load_brief(store, "user-a", "user-a:t1") == {"brief": "Brief A", "alert_level": "RED"}
    assert load_brief(store, "user-b", "user-a:t1") is None
    assert load_brief(store, "user-a", "user-a:t2") is None


def test_save_refuses_an_empty_user():
    with pytest.raises(ValueError, match="user_id"):
        save_brief(InMemoryStore(), "", "t1", "x", "RED")


def test_build_store_without_url_is_in_memory():
    assert isinstance(build_store(""), InMemoryStore)
