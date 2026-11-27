"""Ratio lookup loop: the model asks for ratios through the tool, results go back to it, and the loop has a step limit."""

import json

from app.agents.ratio_lookup import MAX_TOOL_STEPS, ratio_lookups
from app.finance.fixtures_io import load_statements
from app.finance.ratios import compute_all, to_state_form
from tests.helpers import FINISH_REPLY, FIXTURES, LOOKUP_REPLY, PromptRecorder, scripted

LOOKUP_UNKNOWN = json.dumps({"action": "get_ratio", "name": "pe_ratio", "year": "FY2025"})
LOOKUP_ROE = json.dumps({"action": "get_ratio", "name": "roe", "year": "FY2025"})


def ratio_state() -> dict:
    return {"ratios": to_state_form(compute_all(load_statements(FIXTURES)))}


def test_one_lookup_then_finish_returns_the_fixture_value_and_the_result_goes_back_to_the_model():
    recorder = PromptRecorder()
    update = ratio_lookups(ratio_state(), llm=scripted(LOOKUP_REPLY, FINISH_REPLY, recorder=recorder))
    assert update == {"lookups": ["current_ratio FY2025 = 1.1000"]}
    assert recorder.count_prefix("ROLE: ratio lookup") == 2
    assert "current_ratio FY2025 = 1.1000" in recorder.prompts[1]  # the second call sees the first result


def test_unknown_ratio_becomes_an_observation_and_the_loop_goes_on():
    update = ratio_lookups(ratio_state(), llm=scripted(LOOKUP_UNKNOWN, LOOKUP_ROE, FINISH_REPLY))
    assert update["lookups"][0].startswith("error: unknown ratio 'pe_ratio'")
    assert update["lookups"][1] == "roe FY2025 = 0.1167"
    assert "warnings" not in update


def test_loop_stops_at_the_step_limit_with_a_warning():
    recorder = PromptRecorder()
    replies = [LOOKUP_REPLY] * MAX_TOOL_STEPS  # the model never finishes
    update = ratio_lookups(ratio_state(), llm=scripted(*replies, recorder=recorder))
    assert MAX_TOOL_STEPS == 3
    assert recorder.count_prefix("ROLE: ratio lookup") == 3
    assert len(update["lookups"]) == 3
    assert update["warnings"] == ["ratio lookups stopped after 3 steps"]


def test_invalid_reply_stops_the_loop_with_a_warning_and_keeps_the_lookups_so_far():
    update = ratio_lookups(ratio_state(), llm=scripted(LOOKUP_ROE, "no", "no"))
    assert update["lookups"] == ["roe FY2025 = 0.1167"]
    assert update["warnings"][0].startswith("ratio lookups stopped: ")


def test_malformed_year_becomes_an_observation_not_a_crash():
    bad_year = json.dumps({"action": "get_ratio", "name": "roe", "year": "2025"})
    update = ratio_lookups(ratio_state(), llm=scripted(bad_year, FINISH_REPLY))
    assert update["lookups"][0].startswith("error: '2025' is not a fiscal year")
