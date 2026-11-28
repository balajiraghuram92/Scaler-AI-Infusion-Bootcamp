"""Run cost: re-plans multiply the whole attempt, searches included. Plain Decimal, no model."""
from decimal import Decimal

import pytest

from app.cost import Prices, attempt_cost, run_cost

PRICES = Prices(
    input_per_million=Decimal("3"),
    output_per_million=Decimal("15"),
    search_credit=Decimal("0.005"),
)


def test_one_attempt_worked_example():
    # 10,000 in = 0.03; 2,000 out = 0.03; 5 searches = 0.025 => 0.085 per attempt
    assert attempt_cost(10_000, 2_000, 5, PRICES) == Decimal("0.085")


def test_each_replan_adds_a_whole_attempt():
    assert run_cost(1, 10_000, 2_000, 5, PRICES) == Decimal("0.0850")
    assert run_cost(3, 10_000, 2_000, 5, PRICES) == Decimal("0.2550")  # first plan plus two re-plans


def test_the_run_cost_is_linear_in_attempts():
    one = run_cost(1, 10_000, 2_000, 5, PRICES)
    assert run_cost(2, 10_000, 2_000, 5, PRICES) == 2 * one


@pytest.mark.parametrize("attempts", [0, -1])
def test_a_run_needs_at_least_one_attempt(attempts):
    with pytest.raises(ValueError):
        run_cost(attempts, 1, 1, 1, PRICES)


def test_negative_counts_are_refused():
    with pytest.raises(ValueError):
        attempt_cost(-1, 0, 0, PRICES)
