"""Diagram requests: found in the guideline, generated as Mermaid, and placed in the graph. Offline. Phase 4b tests."""

from __future__ import annotations

import asyncio

import pytest

from app.graph import run_blog
from app.tools.diagrams import clean_mermaid, find_diagram_requests, generate_diagrams
from tests.fakes import DRAFT_CITED, PLAN_1, PLAN_2, PLAN_3, REVIEW_PASS, TOPIC, FIXTURES, make_deps, scripted_llm


def test_the_fixture_guideline_has_one_diagram_request():
    requests = find_diagram_requests((FIXTURES / "guideline.md").read_text(encoding="utf-8"))
    assert requests == ["Generate mermaid diagram: compare prompt engineering and context engineering."]


def test_generated_diagram_is_wrapped_in_a_mermaid_fence():
    blocks = asyncio.run(generate_diagrams(["compare two things"], scripted_llm(["graph TD\nA-->B"])))
    assert blocks == ["```mermaid\ngraph TD\nA-->B\n```"]


def test_fenced_reply_is_unwrapped_before_the_check():
    assert clean_mermaid("```mermaid\nflowchart LR\nA-->B\n```") == "flowchart LR\nA-->B"


def test_reply_that_is_not_mermaid_raises():
    with pytest.raises(ValueError, match="not Mermaid"):
        clean_mermaid("Sure! Here is a diagram of your idea.")


def test_no_requests_means_no_llm_call_in_the_graph():
    deps, _, tracer = make_deps([PLAN_1, PLAN_2, PLAN_3, DRAFT_CITED, REVIEW_PASS])
    result = asyncio.run(run_blog(deps, TOPIC, "A brief with no diagram request."))
    assert result.status == "passed"  # five replies only: a media call would have used one of them
    assert tracer.count("brown.media") == 1  # the node ran, with zero diagrams


def test_diagram_request_in_the_brief_adds_one_media_call_before_writing():
    brief = (FIXTURES / "guideline.md").read_text(encoding="utf-8")
    replies = [PLAN_1, PLAN_2, PLAN_3, "graph TD\nA-->B", DRAFT_CITED, REVIEW_PASS]
    deps, _, tracer = make_deps(replies)

    result = asyncio.run(run_blog(deps, TOPIC, brief))

    assert result.status == "passed"
    assert tracer.count("brown.media") == 1
    assert tracer.count("brown.write") == 1
