"""The loop: a failed check widens once with web search, regenerates, and stops at the round cap."""

import pytest

from app.graph.runner import answer_question
from app.graph.state import REFUSAL_TEXT
from tests.helpers import GOOD_OVERTIME_DRAFT, OVERTIME_Q, grade_json, route_json
from tests.stubs import StubWebSearch
from tests.world import build_world

PDF_PASSES_RETRIEVAL = {
    "router": [route_json("pdf")],
    "doc_grader": [grade_json("yes"), grade_json("no"), grade_json("no")],
}


@pytest.mark.parametrize("max_rounds", [1, 2, 3])
def test_loop_stops_at_the_round_cap_then_refuses(max_rounds):
    queues = {
        **PDF_PASSES_RETRIEVAL,
        "generator": [GOOD_OVERTIME_DRAFT] * 3,
        "grounding": [grade_json("no")] * 3,  # every round is judged not grounded
    }
    graph, llm, web = build_world(queues, max_rounds=max_rounds)

    result = answer_question(graph, OVERTIME_Q)

    assert llm.roles_seen.count("generator") == max_rounds
    assert result.rounds == max_rounds
    assert result.reply == REFUSAL_TEXT
    assert result.citations == []
    assert result.trace[-1] == "refuse"
    # The widen step runs once, and only when there is a round left to use it in.
    assert len(web.queries) == (1 if max_rounds > 1 else 0)


def test_unreadable_draft_is_retried_not_crashed_on():
    queues = {
        **PDF_PASSES_RETRIEVAL,
        "generator": ["this is not JSON at all", GOOD_OVERTIME_DRAFT],
        "grounding": [grade_json("yes")],
        "answer_grader": [grade_json("yes")],
    }
    graph, _, web = build_world(queues)

    result = answer_question(graph, OVERTIME_Q)

    assert result.trace.count("generate") == 2
    assert result.rounds == 2
    assert result.citations == ["p2-c1"]
    assert web.queries == [OVERTIME_Q]  # the failed round widened the evidence once


def test_answer_grader_rejection_also_goes_back_into_the_loop():
    queues = {
        **PDF_PASSES_RETRIEVAL,
        "generator": [GOOD_OVERTIME_DRAFT, GOOD_OVERTIME_DRAFT],
        "grounding": [grade_json("yes"), grade_json("yes")],
        "answer_grader": [grade_json("no"), grade_json("yes")],
    }
    graph, _, _ = build_world(queues)

    result = answer_question(graph, OVERTIME_Q)

    assert result.trace[-1] == "finalize"
    assert result.rounds == 2


@pytest.mark.parametrize("fail", [False, True])
def test_no_evidence_anywhere_refuses_without_generating(fail):
    queues = {
        "router": [route_json("pdf")],
        "doc_grader": [grade_json("no"), grade_json("no"), grade_json("no")],
    }
    graph, llm, _ = build_world(queues, web=StubWebSearch([], fail=fail))

    result = answer_question(graph, OVERTIME_Q)

    assert result.trace == ["route_question", "retrieve", "grade_documents", "web_search", "refuse"]
    assert "generator" not in llm.roles_seen
    assert result.reply == REFUSAL_TEXT
