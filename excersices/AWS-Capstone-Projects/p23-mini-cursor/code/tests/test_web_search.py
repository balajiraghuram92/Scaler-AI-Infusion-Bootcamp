"""Phase 8 reference, offline part: reading a hosted-search reply and the empty-question check.

The live call (ask_with_web_search against a real provider) is NOT run here. Flagged in app/tools/web_search.py.
"""

from __future__ import annotations

import pytest
from langchain_core.messages import AIMessage

from app.tools.web_search import Citation, ask_with_web_search, extract_answer


def test_text_and_cited_urls_are_read_and_repeats_dropped():
    reply = AIMessage(content=[
        {"type": "server_tool_use", "name": "web_search", "input": {"query": "pytest latest"}},
        {"type": "web_search_tool_result", "content": [{"type": "web_search_result", "url": "https://x.example/unused"}]},
        {"type": "text", "text": "Version two is the latest release.", "citations": [
            {"type": "web_search_result_location", "url": "https://docs.example/pytest", "title": "pytest docs"},
            {"type": "web_search_result_location", "url": "https://docs.example/pytest", "title": "pytest docs"},
        ]},
        {"type": "text", "text": " See the changelog.", "citations": [
            {"type": "web_search_result_location", "url": "https://log.example/changes", "title": "Changelog"},
        ]},
    ])
    answer = extract_answer(reply)
    assert answer.text == "Version two is the latest release. See the changelog."
    assert answer.citations == (
        Citation(title="pytest docs", url="https://docs.example/pytest"),
        Citation(title="Changelog", url="https://log.example/changes"),
    )


def test_uncited_search_results_are_not_returned_as_sources():
    reply = AIMessage(content=[
        {"type": "web_search_tool_result", "content": [{"type": "web_search_result", "url": "https://x.example/a"}]},
        {"type": "text", "text": "No source cited here."},
    ])
    answer = extract_answer(reply)
    assert answer.citations == ()
    assert answer.text == "No source cited here."


def test_plain_string_reply_has_no_citations():
    answer = extract_answer(AIMessage(content="  just text  "))
    assert answer.text == "just text"
    assert answer.citations == ()


def test_an_empty_question_is_refused_before_any_model_call():
    class NeverCalled:
        def bind_tools(self, tools):  # pragma: no cover - must not run
            raise AssertionError("the model must not be called for an empty question")

    with pytest.raises(ValueError, match="needs a question"):
        ask_with_web_search(NeverCalled(), "   ")  # type: ignore[arg-type]
