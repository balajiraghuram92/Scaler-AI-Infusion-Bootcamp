"""Graph flow: interrupts, save only after approve, the fact-check retry, and failure paths. Offline."""

import pytest
from langgraph.types import Command
from sqlalchemy import func, select

from app.graph import build_graph
from app.store import NpsCallback, NpsRun
from tests.fakes import BAD_BRIEF, GOOD_BRIEF, RoutedFakeChat, standard_rules


def make_graph(sessions, rules):
    return build_graph(RoutedFakeChat(rules=rules), sessions)


def cfg(thread: str, user: str = "user-a") -> dict:
    return {"configurable": {"thread_id": thread, "user_id": user}}


def count(sessions, model) -> int:
    with sessions() as session:
        return int(session.scalar(select(func.count()).select_from(model)))


def start_to_approval(graph, config) -> dict:
    first = graph.invoke({"message": "Why did NPS drop this quarter?"}, config)
    assert first["__interrupt__"][0].value["kind"] == "input"
    second = graph.invoke(Command(resume={"scenario": "house", "focus": "wealth clients"}), config)
    card = second["__interrupt__"][0].value
    assert card["kind"] == "approval"
    return card


def test_nothing_is_saved_before_the_approval_decision(sessions):
    graph = make_graph(sessions, standard_rules())
    card = start_to_approval(graph, cfg("t1"))
    assert card["payload"]["response_ids"][:3] == ["R034", "R035", "R038"]
    assert count(sessions, NpsRun) == 0
    assert count(sessions, NpsCallback) == 0


def test_save_happens_only_after_approve_and_rows_equal_the_card(sessions):
    graph = make_graph(sessions, standard_rules())
    config = cfg("t2")
    card = start_to_approval(graph, config)
    final = graph.invoke(Command(resume={"decision": "approve",
                                         "payload_hash": card["payload"]["payload_hash"]}), config)
    assert "Queued 10 callbacks" in final["reply"]
    with sessions() as session:
        run = session.scalars(select(NpsRun)).one()
        saved_ids = {row.response_id for row in session.scalars(select(NpsCallback))}
    assert run.user_id == "user-a"
    assert run.alert_level == "RED"
    assert run.fact_check_passed is True
    assert saved_ids == set(card["payload"]["response_ids"])


def test_reject_saves_nothing_and_says_so(sessions):
    graph = make_graph(sessions, standard_rules())
    config = cfg("t3")
    start_to_approval(graph, config)
    final = graph.invoke(Command(resume={"decision": "reject"}), config)
    assert "nothing was sent or saved" in final["reply"]
    assert count(sessions, NpsRun) == 0
    assert count(sessions, NpsCallback) == 0


def test_approval_with_a_different_payload_hash_is_not_saved(sessions):
    graph = make_graph(sessions, standard_rules())
    config = cfg("t4")
    start_to_approval(graph, config)
    final = graph.invoke(Command(resume={"decision": "approve", "payload_hash": "tampered"}), config)
    assert "changed after review" in final["reply"]
    assert count(sessions, NpsRun) == 0
    assert count(sessions, NpsCallback) == 0


def test_wrong_figure_is_caught_and_the_writer_retries_once(sessions):
    graph = make_graph(sessions, standard_rules(first=BAD_BRIEF, retry=GOOD_BRIEF))
    config = cfg("t5")
    start_to_approval(graph, config)
    state = graph.get_state(config).values
    assert state["writer_attempts"] == 2
    assert state["fact_check"]["passed"] is True
    assert not state["reply"].startswith("⚠️")


def test_two_failed_fact_checks_ship_with_a_warning_banner(sessions):
    graph = make_graph(sessions, standard_rules(first=BAD_BRIEF, retry=BAD_BRIEF))
    config = cfg("t6")
    start_to_approval(graph, config)
    state = graph.get_state(config).values
    assert state["writer_attempts"] == 2
    assert state["fact_check"]["passed"] is False
    assert state["reply"].startswith("⚠️ Fact check failed: overall NPS: expected +7.5")


def test_missing_survey_ends_the_run_before_any_question(sessions, monkeypatch):
    monkeypatch.delenv("NPS_SURVEY_PATH")
    graph = make_graph(sessions, standard_rules())
    result = graph.invoke({"message": "Why?"}, cfg("t7"))
    assert "__interrupt__" not in result
    assert result["reply"].startswith("I cannot run the NPS analysis")
    assert "NPS_SURVEY_PATH" in result["reply"]


def test_invalid_settings_fall_back_to_house_with_a_warning(sessions):
    graph = make_graph(sessions, standard_rules())
    config = cfg("t8")
    graph.invoke({"message": "Why?"}, config)
    graph.invoke(Command(resume={"scenario": "bogus"}), config)
    settings = graph.get_state(config).values["settings"]
    assert settings["scenario"] == "house"
    assert settings["rates"] == {"promoter": 0.03, "passive": 0.10, "detractor": 0.25}
    assert settings["warning"].startswith("invalid settings")


def test_unusable_model_output_raises_and_saves_nothing(sessions):
    rules = standard_rules()
    rules[0] = ("ROLE:score_analyst", "not json at all")
    graph = make_graph(sessions, rules)
    config = cfg("t9")
    graph.invoke({"message": "Why?"}, config)
    with pytest.raises(ValueError, match="no JSON object"):
        graph.invoke(Command(resume={"scenario": "house", "focus": ""}), config)
    assert count(sessions, NpsRun) == 0


def test_three_analysts_run_by_role_and_the_planner_waits_for_all_three(sessions):
    fake = RoutedFakeChat(rules=standard_rules())
    graph = build_graph(fake, sessions)
    config = cfg("t10")
    start_to_approval(graph, config)
    # Routing is by role marker, not call order. The three analysts run in parallel, so their order may vary.
    assert set(fake.calls[:3]) == {"ROLE:score_analyst", "ROLE:voice_of_customer", "ROLE:churn_risk"}
    assert fake.calls[3:] == ["ROLE:action_planner", "ROLE:report_writer"]
    reply = graph.get_state(config).values["reply"]
    assert reply.startswith("Assumptions: churn scenario house (promoter 3%, passive 10%, detractor 25%).")
