"""Money maths in integer minor units (paise). No floats. Never LLM output."""

from __future__ import annotations


def require_positive_minor(amount: int) -> int:
    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        raise ValueError("amount must be a positive integer number of minor units")
    return amount


def minimum_next_bid(current_minor: int, increment_minor: int, has_bids: bool) -> int:
    """First bid must reach the starting price. Later bids must beat the current price by one increment.

    The SQL predicate in services/bid_rules.py uses the same rule.
    tests/test_bidding_race.py::test_minimum_boundary_is_exact checks that they agree.
    """
    if not has_bids:
        return current_minor
    return current_minor + increment_minor
