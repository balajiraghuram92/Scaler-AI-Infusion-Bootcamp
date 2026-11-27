"""All ten patterns return a Result on the fixture with the scripted model, and the routing and hop-limit behaviour."""

import pytest

from app.config import MAX_HOPS, MAX_QUERIES, MAX_REVISIONS
from app.ingest.chunking import chunk_corpus
from app.patterns import PATTERNS, run_pattern
from tests.fakes import DEFAULT_RESPONSES, ScriptedChatModel


def test_registry_holds_the_ten_patterns_in_order():
    assert list(PATTERNS) == [
        "1-naive",
        "2-routing",
        "3-rewrite",
        "4-multihop",
        "5-self-reflective",
        "6-corrective",
        "7-hyde",
        "8-planner-checker",
        "9-tool-agent",
        "10-rerank",
    ]


@pytest.mark.parametrize("name", list(PATTERNS))
def test_pattern_returns_a_result_on_the_fixture(name, case, retriever, model, web, docs):
    result = run_pattern(name, case.question, retriever, model, web=web)
    known = {c.chunk_id for c in chunk_corpus(docs)} | {"web:1"}
    assert result.pattern == name
    assert result.question == case.question
    assert result.answer.strip()
    assert result.abstained is False
    assert result.llm_calls >= 1
    assert result.retrieval_calls >= 1
    assert result.citations, "the scripted answer cites three policies"
    assert set(result.citations) <= known


def test_routing_searches_only_the_chosen_domains(case, retriever, model):
    result = run_pattern("2-routing", case.question, retriever, model)
    assert any(step.startswith("search[escalation,records,surveillance]") for step in result.steps)


def test_bad_router_output_falls_back_to_every_domain(case, retriever, docs):
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "route": "I would search the surveillance policy"})
    result = run_pattern("2-routing", case.question, retriever, model)
    assert any(step.startswith("search[all]") for step in result.steps)


def test_multihop_stops_at_the_hop_limit(case, retriever):
    five_hops = '{"queries": ["q1", "q2", "q3", "q4", "q5"]}'
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "decompose": five_hops})
    result = run_pattern("4-multihop", case.question, retriever, model)
    assert result.retrieval_calls == MAX_HOPS


@pytest.mark.parametrize(("pattern", "task"), [("3-rewrite", "rewrite"), ("8-planner-checker", "plan")])
def test_query_lists_are_cut_to_the_query_cap(case, retriever, pattern, task):
    six_queries = '{"queries": ["q1", "q2", "q3", "q4", "q5", "q6"]}'
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, task: six_queries})
    result = run_pattern(pattern, case.question, retriever, model)
    assert result.retrieval_calls == MAX_QUERIES


def test_checker_sends_the_draft_back_once_then_abstains(case, retriever):
    refuse = '{"approved": false, "issues": "no deadline for the record"}'
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "check": refuse})
    result = run_pattern("8-planner-checker", case.question, retriever, model)
    assert model.calls.count("check") == MAX_REVISIONS + 1
    assert model.calls.count("revise") == MAX_REVISIONS
    assert result.abstained is True
