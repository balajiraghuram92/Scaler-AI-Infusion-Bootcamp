"""Lab 2B rebalancing rules: the cap, the defensive floor, the total, and trades that must net to zero."""

from decimal import Decimal

import pytest

from bots.finance_agent.finance.rebalance import RebalanceRules, apply_trades, rule_violations

D = Decimal
RULES = RebalanceRules()  # 35 percent cap per sector, 30 percent floor for Healthcare plus Utilities
START = {"Technology": D("40"), "Healthcare": D("20"), "Utilities": D("10"), "Energy": D("10"), "Financials": D("20")}


def test_start_portfolio_breaks_only_the_sector_cap():
    problems = rule_violations(START, RULES)
    assert problems == ["Technology is 40 percent, above the 35 percent cap"]


def test_agent_proposal_passes_every_rule():
    after = apply_trades(START, {"Technology": D("-8"), "Healthcare": D("6"), "Utilities": D("2")})
    assert after["Technology"] == D("32") and after["Healthcare"] == D("26")
    assert rule_violations(after, RULES) == []


def test_client_tweak_exits_energy_and_still_passes():
    after = apply_trades(
        apply_trades(START, {"Technology": D("-8"), "Healthcare": D("6"), "Utilities": D("2")}),
        {"Energy": D("-10"), "Utilities": D("10")},
    )
    assert after["Energy"] == D("0")
    assert rule_violations(after, RULES) == []


def test_weights_that_do_not_total_100_are_reported():
    problems = rule_violations({"Healthcare": D("30"), "Technology": D("30")}, RULES)
    assert "weights add up to 60, not 100" in problems


def test_defensive_floor_is_enforced():
    weights = {"Technology": D("30"), "Financials": D("40"), "Healthcare": D("20"), "Energy": D("10")}
    assert any("below the 30 floor" in p for p in rule_violations(weights, RULES))


def test_trades_must_net_to_zero():
    with pytest.raises(ValueError, match="net to zero"):
        apply_trades(START, {"Technology": D("-8"), "Healthcare": D("6")})


def test_cannot_sell_more_than_is_held():
    with pytest.raises(ValueError, match="cannot sell more"):
        apply_trades(START, {"Energy": D("-11"), "Utilities": D("11")})
