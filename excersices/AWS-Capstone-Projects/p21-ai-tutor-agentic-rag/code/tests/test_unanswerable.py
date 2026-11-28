"""The five unanswerable questions (tests/fixtures/unanswerable_questions.json, DESIGN section 12 item 8).

Scripted offline: the model's replies are fixed, so these check the wiring, not the model. The case
passes when the tutor says the docs do not cover it, names what they do cover, gives no citation link,
and writes no numbered steps or code. Whether a live model behaves this way is the live check in phase S9.
"""

import json
import re
from pathlib import Path

import pytest

from tests.helpers_docs import answer_text, build_fixture_site, events_of, run_turn, text, tool_call

CASES = json.loads((Path(__file__).parent / "fixtures" / "unanswerable_questions.json").read_text(encoding="utf-8"))
KEYWORD = {"U1": "sagemaker", "U2": "gpu", "U3": "pricing", "U4": "rate", "U5": "jax"}  # one term per case for the grep


def _refusal(case: dict) -> str:
    return f"The selected docs do not cover this, so I will not guess. They do cover {case['may_offer'][0]}."


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_unanswerable_case_gets_not_covered_and_no_citation(tmp_path, case):
    assert case["expected"] == "not_covered"
    replies = [tool_call("retrieve_tutor_context", {"query": case["question"]}, "u1"), text(_refusal(case))]
    state, _ = build_fixture_site(tmp_path / "kb", replies)
    events = run_turn(state, case["question"])
    answer = answer_text(events)
    assert "do not cover" in answer
    assert "http" not in answer, "an unanswerable question must carry no citation link"
    assert "```" not in answer and not re.search(r"^\s*\d+\.", answer, re.M), "no invented steps or code"


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_unanswerable_case_makes_no_more_than_one_kb_command(tmp_path, case):
    command = f"grep -rn -i -m 20 {KEYWORD[case['id']]} raw"
    replies = [
        tool_call("retrieve_tutor_context", {"query": case["question"]}, "u1"),
        tool_call("run_kb_command", {"command": command}, "u2"),
        text(_refusal(case)),
    ]
    state, _ = build_fixture_site(tmp_path / "kb", replies)
    events = run_turn(state, case["question"])
    kb_calls = [c for c in events_of(events, "tool-call") if c["name"] == "run_kb_command"]
    assert len(kb_calls) <= 1
    assert "do not cover" in answer_text(events)
