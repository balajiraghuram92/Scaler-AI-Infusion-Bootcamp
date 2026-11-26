"""Pattern 5 stops at its loop limit, and stops early when the grader is satisfied."""

import pytest

from app.config import MAX_ATTEMPTS
from app.patterns.self_reflective import answer
from tests.fakes import DEFAULT_RESPONSES, UNSUPPORTED, ScriptedChatModel


def test_retries_stop_at_the_explicit_limit(case, retriever):
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "grade_evidence": UNSUPPORTED})
    result = answer(case.question, retriever, model, max_attempts=3)
    assert result.retrieval_calls == 3
    assert model.calls.count("grade_evidence") == 3
    assert model.calls.count("retry_query") == 2  # one rewrite between each pair of attempts
    assert result.abstained is True
    assert result.steps[-1].startswith("stopped after 3 attempts")


def test_default_limit_comes_from_config(case, retriever):
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "grade_evidence": UNSUPPORTED})
    result = answer(case.question, retriever, model)
    assert result.retrieval_calls == MAX_ATTEMPTS


def test_stops_early_once_the_grader_is_satisfied(case, retriever):
    grades = [UNSUPPORTED, '{"sufficient": true, "reason": "now complete"}']
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "grade_evidence": grades})
    result = answer(case.question, retriever, model)
    assert result.retrieval_calls == 2
    assert result.abstained is False


def test_zero_attempts_is_rejected(case, retriever, model):
    with pytest.raises(ValueError, match="max_attempts"):
        answer(case.question, retriever, model, max_attempts=0)
