"""Evaluator-optimizer loop: stops at pass or at 3 writer rounds, and an invalid verdict counts as a fail."""

from bots.finance_agent.agents.news_loop import MAX_NEWS_ROUNDS, evaluate_news, route_after_eval, write_news
from bots.finance_agent.finance.fixtures_io import load_news, load_statements, load_transcript
from bots.finance_agent.finance.ratios import compute_all, to_state_form
import json

from tests.finance_agent.helpers import DRAFT_REPLY, FAIL_REPLY, FIXTURES, PASS_REPLY, PromptRecorder, scripted


def base_state() -> dict:
    return {
        "ratios": to_state_form(compute_all(load_statements(FIXTURES))),
        "news": [item.model_dump(mode="json") for item in load_news(FIXTURES)],
        "transcript": load_transcript(FIXTURES),
        "as_of": "2026-11-20",
        "news_round": 0,
        "news_feedback": "",
        "news_draft": {"bullets": []},
    }


def run_loop_like_the_graph(state: dict, llm) -> None:
    """Drive the same node functions the graph wires, with a guard so a bug cannot hang the test."""
    for _ in range(MAX_NEWS_ROUNDS + 2):
        state.update(write_news(state, llm=llm))
        state.update(evaluate_news(state, llm=llm))
        if route_after_eval(state) == "bull_analyst":
            return
    raise AssertionError("loop did not stop")


def test_loop_stops_at_three_writer_rounds_when_the_evaluator_always_fails():
    recorder = PromptRecorder()
    llm = scripted(DRAFT_REPLY, FAIL_REPLY, DRAFT_REPLY, FAIL_REPLY, DRAFT_REPLY, FAIL_REPLY, recorder=recorder)
    state = base_state()
    run_loop_like_the_graph(state, llm)
    assert state["news_round"] == MAX_NEWS_ROUNDS == 3
    assert recorder.count_prefix("ROLE: news writer") == 3
    assert state["news_passed"] is False
    assert any("not verified after 3 rounds" in warning for warning in state["warnings"])


def test_loop_stops_early_when_the_evaluator_passes():
    recorder = PromptRecorder()
    llm = scripted(DRAFT_REPLY, PASS_REPLY, recorder=recorder)
    state = base_state()
    run_loop_like_the_graph(state, llm)
    assert state["news_round"] == 1
    assert state["news_passed"] is True
    assert recorder.count_prefix("ROLE: news writer") == 1


def test_invalid_verdict_counts_as_a_fail_and_loops_back():
    state = base_state()
    llm = scripted(DRAFT_REPLY, "not json", "still not json")
    state.update(write_news(state, llm=llm))
    state.update(evaluate_news(state, llm=llm))
    assert state["news_passed"] is False
    assert route_after_eval(state) == "write_news"


def test_invalid_writer_reply_is_failed_without_asking_the_evaluator():
    recorder = PromptRecorder()
    state = base_state()
    llm = scripted("not json", "still not json", PASS_REPLY, recorder=recorder)  # PASS_REPLY must never be used
    state.update(write_news(state, llm=llm))
    state.update(evaluate_news(state, llm=llm))
    assert recorder.count_prefix("ROLE: news writer") == 2
    assert recorder.count_prefix("ROLE: evaluator") == 0
    assert state["news_passed"] is False


def test_route_after_eval_limits():
    assert route_after_eval({"news_passed": False, "news_round": 1}) == "write_news"
    assert route_after_eval({"news_passed": True, "news_round": 1}) == "bull_analyst"
    assert route_after_eval({"news_passed": False, "news_round": 3}) == "bull_analyst"


def test_a_stale_source_fails_the_round_without_asking_the_evaluator():
    recorder = PromptRecorder()
    state = base_state()
    stale = json.dumps({"bullets": ["Port delays eased this week [N3]."]})  # N3 is dated 14 Nov, outside the window
    llm = scripted(stale, PASS_REPLY, recorder=recorder)  # PASS_REPLY must never be used
    state.update(write_news(state, llm=llm))
    state.update(evaluate_news(state, llm=llm))
    assert recorder.count_prefix("ROLE: evaluator") == 0
    assert state["news_passed"] is False
    assert "outside" in state["news_feedback"]
