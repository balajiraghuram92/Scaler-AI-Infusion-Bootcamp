"""Tests for CA5: seeded bug eval, retrieval eval metrics against hand math, and exit codes 0/1/2/3."""

from __future__ import annotations

import pytest

from bots.issue_intel.eval.retrieval_eval import RetrievalEvalReport, count_leakage, recall_at_k, reciprocal_rank
from bots.issue_intel.eval.run_eval import evaluate_all, format_scorecard
from bots.issue_intel.eval.seeded_bugs import SeededBugReport, percentile
from bots.issue_intel.rag.schemas import CorpusRecord


def test_retrieval_metrics_match_hand_calculation() -> None:
    retrieved = ["R3", "R1", "R4", "R2", "R9", "R10"]
    expected = ["R1", "R2", "R99"]
    # R1 and R2 appear in top 5 (R99 does not) -> 2/3
    assert recall_at_k(retrieved, expected, k=5) == pytest.approx(2 / 3)
    # First expected item is R1 at 1-indexed rank 2 -> MRR = 0.5
    assert reciprocal_rank(retrieved, expected) == pytest.approx(0.5)
    assert reciprocal_rank(["X", "Y"], expected) == 0.0
    assert percentile([10.0, 20.0, 30.0, 40.0], 50) == pytest.approx(25.0)

    recs = [
        CorpusRecord(record_id="A", source_kind="jira", title="t", text="x", scope="internal"),
        CorpusRecord(record_id="B", source_kind="jira", title="t", text="x", scope="restricted", summary_only=True),
    ]
    assert count_leakage(recs, {"public", "internal"}) == 1


def _ok_bugs() -> SeededBugReport:
    return SeededBugReport(
        cases=8,
        expected_counts={"clean": 2},
        actual_counts={"clean": 2},
        fix_rate=0.875,
        wrong_outcomes=[],
        cost_per_run_usd=0.001,
        p50_latency_ms=10.0,
        p95_latency_ms=20.0,
    )


def test_eval_exit_codes_for_leakage_quality_and_harness_error() -> None:
    leak_card = evaluate_all(
        bug_runner=_ok_bugs,
        retrieval_runner=lambda: RetrievalEvalReport(
            questions=10, recall_at_5=0.9, mrr=0.9, citation_validity=1.0, leakage_count=1
        ),
    )
    assert leak_card.exit_code == 2

    low_quality = evaluate_all(
        bug_runner=_ok_bugs,
        retrieval_runner=lambda: RetrievalEvalReport(
            questions=10, recall_at_5=0.2, mrr=0.2, citation_validity=1.0, leakage_count=0
        ),
    )
    assert low_quality.exit_code == 1

    def boom():
        raise RuntimeError("broken fixture")

    err_card = evaluate_all(bug_runner=boom)
    assert err_card.exit_code == 3


def test_full_offline_eval_passes_with_exit_zero() -> None:
    card = evaluate_all()
    assert card.exit_code == 0, format_scorecard(card)
    assert card.seeded_bugs.cases == 8
    assert card.seeded_bugs.wrong_outcomes == []
    assert card.retrieval.questions == 10
    assert card.retrieval.leakage_count == 0
    assert card.retrieval.citation_validity == 1.0
