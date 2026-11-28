"""P10. Weighted reliability (0.45 authority, 0.25 freshness, 0.15 identity, 0.15 completeness). It is reported per source and
never changes a verdict: the run's verdicts are the same whether or not the score is read."""
import asyncio

import pytest

from app.checks.reliability import WEIGHTS, completeness, weighted_reliability
from app.run import run_research
from tests.fakes import make_deps
from tests.loaders import load_brief

REGISTRY = "https://registry.regulator.example/payment-aggregators/nimbuspay"
FORUM = "https://forum-chatter.example/threads/nimbuspay-licence-2024"


def test_the_weights_sum_to_one():
    assert sum(WEIGHTS) == pytest.approx(1.0)


def test_a_fresh_complete_regulator_page_scores_near_the_top():
    assert weighted_reliability(tier=1, freshness_score=1.0, identity=1.0, complete=1.0) == pytest.approx(0.9325, abs=0.001)


def test_a_tier_3_page_with_no_quote_and_a_weak_identity_scores_low():
    assert weighted_reliability(tier=3, freshness_score=0.0, identity=0.25, complete=0.5) == pytest.approx(0.2475, abs=0.001)


def test_completeness_counts_a_date_and_a_quote_halfway_each():
    assert completeness(True, False) == 0.5
    assert completeness(True, True) == 1.0
    assert completeness(False, False) == 0.0


def test_the_run_reports_a_higher_score_for_the_regulator_than_for_the_forum():
    result = asyncio.run(run_research(load_brief(), make_deps()))
    scores = {source.url: source.reliability for source in result.sources}
    assert scores[REGISTRY] > scores[FORUM]


def test_the_score_does_not_change_the_verdicts():
    result = asyncio.run(run_research(load_brief(), make_deps()))
    assert {v.check_id: v.verdict for v in result.verdicts} == {
        "c1": "verified", "c2": "contradicted", "c3": "contradicted", "c4": "unknown", "c5": "contradicted",
    }
