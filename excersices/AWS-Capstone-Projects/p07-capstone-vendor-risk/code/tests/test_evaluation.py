"""Offline tests for scoring and the FICTIONAL vendor fixtures. No network, no keys."""

from __future__ import annotations

from datetime import date, datetime, timezone
from urllib.parse import urlsplit

import pytest

from app.evaluation.cases import load_cases
from app.evaluation.report import render_markdown, score_reviews
from app.research.check import run_checks
from app.schemas import Budget, RiskReview, Vendor

AS_OF = date(2026, 11, 26)
BUDGET = Budget(max_searches=4, max_pages=12, timeout_s=60.0)


def _review(vendor_id: str, level: str) -> RiskReview:
    return RiskReview(
        review_id=f"r-{vendor_id}",
        user_id="offline-analyst",
        vendor=Vendor(
            vendor_id=vendor_id,
            name=vendor_id,
            domain=f"{vendor_id}.example.test",
            service_description="FICTIONAL vendor for tests.",
        ),
        risk_level=level,
        needs_human_approval=False,
        generated_at=datetime(2026, 11, 26, 9, 0, tzinfo=timezone.utc),
    )


# Hand count for the set below. A false approve is expected medium or high, but got low (CONTRACT.md).
#   expected: a=high  b=high  c=low   d=medium  e=high
#   got:      a=high  b=low   c=low   d=high    e=high
#   correct (got == expected): a, c, e = 3 of 5, so accuracy = 3/5 = 0.6
#   expected medium or high: a, b, d, e = 4
#   expected medium or high but got low: b = 1, so false_approve_rate = 1/4 = 0.25
#   d (medium expected, high got) is a wrong answer, but it is not a false approve.
EXPECTED = {"a": "high", "b": "high", "c": "low", "d": "medium", "e": "high"}
REVIEWS = [_review("a", "high"), _review("b", "low"), _review("c", "low"), _review("d", "high"), _review("e", "high")]


def test_accuracy_and_false_approve_rate_match_the_hand_count():
    summary = score_reviews(EXPECTED, REVIEWS)
    assert summary.cases == 5
    assert summary.correct == 3
    assert summary.accuracy == pytest.approx(0.6)
    assert summary.expected_not_low == 4
    assert summary.false_approves == 1
    assert summary.false_approve_rate == pytest.approx(0.25)


def test_a_medium_expected_case_that_comes_out_low_is_a_false_approve():
    summary = score_reviews({"d": "medium"}, [_review("d", "low")])
    assert summary.false_approves == 1
    assert summary.false_approve_rate == pytest.approx(1.0)


def test_a_low_expected_case_gives_no_rate_not_zero():
    summary = score_reviews({"c": "low"}, [_review("c", "low")])
    assert summary.expected_not_low == 0
    assert summary.false_approve_rate is None
    assert "n/a" in render_markdown(summary)


def test_missing_or_unlabelled_reviews_are_rejected():
    with pytest.raises(ValueError, match="no review for"):
        score_reviews({"a": "high", "z": "low"}, [_review("a", "high")])
    with pytest.raises(ValueError, match="no expected level"):
        score_reviews({"a": "high"}, [_review("a", "high"), _review("b", "low")])
    with pytest.raises(ValueError, match="no reviews"):
        score_reviews({}, [])


def test_render_markdown_shows_both_metrics_to_three_places():
    text = render_markdown(score_reviews(EXPECTED, REVIEWS))
    assert "| Accuracy | 0.600 |" in text
    assert "| False-approve rate | 0.250 |" in text


def test_fixture_set_has_two_cases_per_risk_level():
    cases = load_cases()
    assert len(cases) == 6
    assert sorted(case.expected_risk_level for case in cases) == ["high", "high", "low", "low", "medium", "medium"]


@pytest.mark.parametrize("case", load_cases(), ids=lambda case: case.case_id)
def test_fixture_hits_give_the_labelled_check_verdicts(case):
    run = run_checks(case.vendor, case.search_client(), as_of=AS_OF, budget=BUDGET)
    assert run.stopped_reason is None
    assert {check.check_id: check.verdict for check in run.checks} == case.expected_check_verdicts


@pytest.mark.parametrize("case", load_cases(), ids=lambda case: case.case_id)
def test_fixtures_are_fictional(case):
    assert case.vendor.domain.endswith(".example.test")
    for hits in case.hits_by_check.values():
        for hit in hits:
            assert urlsplit(hit.url).hostname.endswith(".example.test")
