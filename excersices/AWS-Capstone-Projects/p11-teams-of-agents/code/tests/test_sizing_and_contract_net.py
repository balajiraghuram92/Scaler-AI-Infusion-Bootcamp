"""PM sizing is Decimal arithmetic under the limits; contract-net awards deterministically and seats bid only for themselves."""

from decimal import Decimal

import pytest

from app.committee.contract_net import Bid, award, run_contract_net
from app.committee.sizing import size_position

D = Decimal


def test_size_scales_with_conviction_and_rounds_down():
    assert size_position(D("0.5"), D("4"), D("20")) == D("2.0")
    assert size_position(D("1"), D("2.37"), D("20")) == D("2.3")  # rounded down, never above the computed size


def test_high_volatility_halves_the_size_and_the_cap_holds():
    assert size_position(D("1"), D("4"), D("70")) == D("2.0")  # above the 60% ceiling
    assert size_position(D("1"), D("10"), D("20")) == D("3.0")  # capped at the 3% single-name cap (28 Nov)


@pytest.mark.parametrize(("conviction", "requested", "vol"), [(D("1.5"), D("4"), D("20")), (D("0.5"), D("-1"), D("20"))])
def test_bad_inputs_are_refused(conviction, requested, vol):
    with pytest.raises(ValueError):
        size_position(conviction, requested, vol)


def test_highest_confidence_wins_and_ties_go_to_the_cheaper_bid():
    bids = [Bid("bull", D("0.7"), 900), Bid("technical", D("0.7"), 300), Bid("macro", D("0.5"), 100)]
    assert award(bids, max_cost_tokens=1000).seat == "technical"


def test_over_budget_or_out_of_range_bids_are_ineligible():
    assert award([Bid("bull", D("0.9"), 5000)], max_cost_tokens=1000) is None
    assert award([Bid("bull", D("1.2"), 10)], max_cost_tokens=1000) is None


def test_run_contract_net_returns_the_winner_and_all_bids():
    seats = {
        "bull": lambda task: Bid("bull", D("0.6"), 400),
        "technical": lambda task: Bid("technical", D("0.8"), 200),
    }
    result = run_contract_net("Is the position size right?", seats, max_cost_tokens=500)
    assert result["winner"] == "technical"
    assert len(result["bids"]) == 2


def test_a_seat_cannot_bid_in_another_seats_name():
    seats = {"bull": lambda task: Bid("bear", D("0.9"), 10)}
    with pytest.raises(ValueError):
        run_contract_net("task", seats, max_cost_tokens=100)
