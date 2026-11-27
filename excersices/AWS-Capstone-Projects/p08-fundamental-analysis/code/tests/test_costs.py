"""P11 token bill: the site's own calculator numbers, reproduced exactly with Decimal. Offline, no prices fetched."""

from decimal import Decimal

from app import costs


def test_one_question_single_agent_small_model():
    # (1606 x 0.25 + 1045 x 2) / 1,000,000
    assert costs.cost_per_question(*costs.SINGLE_AGENT, costs.SMALL) == Decimal("0.0024915")


def test_ten_thousand_questions_a_day_for_a_month():
    assert costs.monthly_cost(10_000, *costs.SINGLE_AGENT, costs.SMALL) == Decimal("747.45")


def test_cheapest_setup_with_batch_and_cache():
    assert costs.monthly_cost(10_000, *costs.SINGLE_AGENT, costs.SMALL, cached=True, batched=True) == Decimal("343.6125")


def test_priciest_setup_agent_meeting_on_flagship():
    assert costs.monthly_cost(10_000, *costs.AGENT_MEETING, costs.FLAGSHIP) == Decimal("30364.875")


def test_cache_halves_only_the_input_price():
    assert costs.cost_per_question(1000, 0, costs.SMALL, cached=True) == Decimal("0.000125")  # 1000 x 0.25 x 0.5
    assert costs.cost_per_question(0, 1000, costs.SMALL, cached=True) == Decimal("0.002")  # output unchanged
