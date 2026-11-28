"""Cutover gate for an embedding-model migration: refuse when the candidate is worse on the golden set."""

import pytest

from app.evaluation.migration import decide_cutover
from app.evaluation.runner import EvalReport


def _report(recall: float, mrr: float = 0.8, ndcg: float = 0.8, answerable: int = 26) -> EvalReport:
    return EvalReport(
        cases=33,
        answerable=answerable,
        unanswerable=33 - answerable,
        k=3,
        recall_at_k=recall,
        precision_at_k=0.3,
        mrr=mrr,
        ndcg_at_k=ndcg,
        context_precision=0.7,
        misses=[],
    )


def test_a_better_candidate_may_cut_over() -> None:
    decision = decide_cutover(_report(0.80), _report(0.88, mrr=0.85))
    assert decision.allowed is True


def test_a_candidate_that_loses_recall_is_refused_and_the_reason_names_the_metric() -> None:
    decision = decide_cutover(_report(0.88), _report(0.83))
    assert decision.allowed is False
    assert "recall_at_k" in decision.reason


def test_a_small_allowed_drop_passes() -> None:
    assert decide_cutover(_report(0.88), _report(0.85), max_drop=0.05).allowed is True


def test_reports_on_different_golden_sets_cannot_be_compared() -> None:
    with pytest.raises(ValueError):
        decide_cutover(_report(0.8), _report(0.8, answerable=20))
