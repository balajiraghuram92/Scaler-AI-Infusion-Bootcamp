"""The no-key simulator runs the real graph with rule-based replies: no keys, no network."""

import os

from app.simulate import simulate
from tests.helpers import CHESS_Q, OVERTIME_Q


def test_handbook_question_takes_the_library_line_with_a_checked_citation(monkeypatch):
    for name in ("TAVILY_API_KEY", "LLM_PROVIDER", "OPENAI_API_KEY"):
        monkeypatch.delenv(name, raising=False)

    result = simulate(OVERTIME_Q)

    assert result.route == "pdf"
    assert result.citations == ["p2-c1"]
    assert result.trace[-1] == "finalize"
    assert result.relevant and result.grounded


def test_time_sensitive_question_takes_the_web_line():
    result = simulate(CHESS_Q)

    assert result.route == "web"
    assert "web_search" in result.trace
    assert result.citations == ["w1"]
    assert "Ada Vance" in result.reply
