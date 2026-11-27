"""Routing with scripted router output. Each test asserts the exact node trace it expects."""

import pytest

from app.graph.runner import answer_question
from tests.helpers import (
    CHESS_Q,
    CLAIM_CHESS,
    GOOD_CHESS_DRAFT,
    GOOD_OVERTIME_DRAFT,
    OVERTIME_Q,
    draft_json,
    grade_json,
    route_json,
)
from tests.world import build_world

HANDBOOK_TRACE = [
    "route_question",
    "retrieve",
    "grade_documents",
    "generate",
    "verify_citations",
    "grade_grounding",
    "grade_answer",
    "finalize",
]
WEB_TRACE = [
    "route_question",
    "web_search",
    "generate",
    "verify_citations",
    "grade_grounding",
    "grade_answer",
    "finalize",
]


def test_handbook_question_is_answered_from_the_passages():
    queues = {
        "router": [route_json("pdf")],
        "doc_grader": [grade_json("yes"), grade_json("no"), grade_json("no")],
        "generator": [GOOD_OVERTIME_DRAFT],
        "grounding": [grade_json("yes")],
        "answer_grader": [grade_json("yes")],
    }
    graph, _, web = build_world(queues)

    result = answer_question(graph, OVERTIME_Q)

    assert result.route == "pdf"
    assert result.trace == HANDBOOK_TRACE
    assert result.citations == ["p2-c1"]
    assert result.rounds == 1
    assert web.queries == []  # the handbook answered, so the web was not searched
    assert "[p2-c1]" in result.reply


def test_web_route_skips_the_handbook_entirely():
    queues = {
        "router": [route_json("web")],
        "generator": [GOOD_CHESS_DRAFT],
        "grounding": [grade_json("yes")],
        "answer_grader": [grade_json("yes")],
    }
    graph, llm, web = build_world(queues)

    result = answer_question(graph, CHESS_Q)

    assert result.trace == WEB_TRACE
    assert web.queries == [CHESS_Q]
    assert "doc_grader" not in llm.roles_seen
    assert "https://example.test/chess-1998" in result.reply
    assert result.citations == ["w1"]


def test_direct_route_has_no_retrieval_grading_or_citations():
    queues = {
        "router": [route_json("direct")],
        "direct": ["Hello. I answer questions about the Ardenvale rider handbook."],
    }
    graph, llm, web = build_world(queues)

    result = answer_question(graph, "Hello there")

    assert result.trace == ["route_question", "direct_answer"]
    assert llm.roles_seen == ["router", "direct"]
    assert result.citations == []
    assert web.queries == []


def test_unreadable_router_output_defaults_to_the_handbook():
    queues = {
        "router": ["I am not sure which source to use"],
        "doc_grader": [grade_json("yes"), grade_json("no"), grade_json("no")],
        "generator": [GOOD_OVERTIME_DRAFT],
        "grounding": [grade_json("yes")],
        "answer_grader": [grade_json("yes")],
    }
    graph, _, _ = build_world(queues)

    result = answer_question(graph, OVERTIME_Q)

    assert result.route == "pdf"
    assert "retrieve" in result.trace


def test_web_fallback_triggers_when_the_handbook_has_no_answer():
    # Nothing in the handbook shares a term with the chess question, so retrieval returns nothing.
    queues = {
        "router": [route_json("pdf")],
        "generator": [GOOD_CHESS_DRAFT],
        "grounding": [grade_json("yes")],
        "answer_grader": [grade_json("yes")],
    }
    graph, llm, web = build_world(queues)

    result = answer_question(graph, CHESS_Q)

    assert result.trace == [
        "route_question",
        "retrieve",
        "grade_documents",
        "web_search",
        "generate",
        "verify_citations",
        "grade_grounding",
        "grade_answer",
        "finalize",
    ]
    assert web.queries == [CHESS_Q]
    assert llm.roles_seen.count("doc_grader") == 0  # no passages were retrieved to grade


def test_web_fallback_also_runs_when_graded_passages_are_all_rejected():
    queues = {
        "router": [route_json("pdf")],
        "doc_grader": [grade_json("no"), grade_json("no"), grade_json("no")],
        "generator": [draft_json([(CLAIM_CHESS, ["w1"])])],
        "grounding": [grade_json("yes")],
        "answer_grader": [grade_json("yes")],
    }
    graph, _, web = build_world(queues)

    result = answer_question(graph, OVERTIME_Q)

    assert "web_search" in result.trace
    assert web.queries == [OVERTIME_Q]


def test_empty_question_is_rejected_before_any_model_call():
    graph, llm, _ = build_world({})

    with pytest.raises(ValueError, match="empty"):
        answer_question(graph, "   ")
    assert llm.roles_seen == []


def test_over_long_question_is_rejected():
    graph, llm, _ = build_world({})

    with pytest.raises(ValueError, match="longer than"):
        answer_question(graph, "x" * 501)
    assert llm.roles_seen == []


def test_router_rules_name_the_configured_topic_and_ask_for_meaning():
    from app.graph.prompts import router_rules

    rules = router_rules("the Transformer paper")

    assert "the Transformer paper" in rules
    assert "not from matching keywords" in rules
    assert "{topic}" not in rules


def test_journey_line_summarises_the_checks_and_marks_direct_as_not_applicable():
    from app.graph.runner import AnswerResult, journey_line

    handbook = AnswerResult(
        reply="x", route="pdf", rounds=1, citations=["p2-c1"], trace=[],
        relevant=True, grounded=True, seconds=3.26,
    )
    direct = AnswerResult(reply="hi", route="direct", rounds=0, citations=[], trace=[], seconds=0.5)

    assert journey_line(handbook) == "route=pdf relevant=yes grounded=yes rounds=1 time=3.3s"
    assert journey_line(direct) == "route=direct relevant=n/a grounded=n/a rounds=0 time=0.5s"
