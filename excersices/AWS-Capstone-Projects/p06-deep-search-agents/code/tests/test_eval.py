"""Offline eval: verdict precision, accuracy and coverage against the hand-labelled fixture."""
import asyncio

import pytest

from app.evals.verdict_eval import score_verdicts, verdicts_by_check
from app.run import run_research
from tests.fakes import make_deps


def test_fixture_precision_is_one_and_coverage_is_three_quarters(brief, expected):
    result = asyncio.run(run_research(brief, make_deps()))
    report = score_verdicts(verdicts_by_check(result), expected)
    assert report.total == 4
    assert report.answered == 3
    assert report.precision == 1.0
    assert report.accuracy == 1.0
    assert report.coverage == 0.75
    assert report.misses == ()


def test_a_wrong_answer_lowers_precision():
    report = score_verdicts({"c1": "contradicted", "c2": "unknown"}, {"c1": "verified", "c2": "verified"})
    assert report.precision == 0.0
    assert report.answered == 1
    assert report.misses == ("c1", "c2")


def test_an_unknown_is_not_a_precision_miss_but_is_an_accuracy_miss():
    report = score_verdicts({"c1": "verified", "c2": "unknown"}, {"c1": "verified", "c2": "verified"})
    assert report.precision == 1.0
    assert report.accuracy == 0.5
    assert report.misses == ("c2",)


def test_mismatched_check_ids_are_rejected():
    with pytest.raises(ValueError):
        score_verdicts({"c1": "verified"}, {"c2": "verified"})
