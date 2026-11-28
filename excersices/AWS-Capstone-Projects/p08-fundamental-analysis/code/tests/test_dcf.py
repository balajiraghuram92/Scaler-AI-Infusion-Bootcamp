"""P8 DCF: rule-based inputs, the hand-worked golden value on the fixture, identities and refusals. Offline."""

import copy
from decimal import Decimal

import pytest

from app import dcf
from app.schemas import CompanyFinancials, MissingInputError


def load(payload: dict) -> CompanyFinancials:
    return CompanyFinancials.model_validate(payload)


def test_fixture_growth_is_capped_and_the_reason_says_so(company_payload):
    inputs = dcf.choose_inputs(load(company_payload))
    assert inputs.growth == Decimal("0.12")  # FCF CAGR 20.2% is more than 3 points from 8%, so capped at 12%
    assert inputs.discount == Decimal("0.09")
    assert inputs.terminal == Decimal("0.03")
    assert "kept between 6% and 12%" in inputs.reasons[0]


def test_baseline_when_fcf_cagr_is_close_to_eight_percent(company_payload):
    payload = copy.deepcopy(company_payload)
    payload["years"][0]["free_cash_flow"] = "100.00"
    payload["years"][2]["free_cash_flow"] = "121.00"  # CAGR 10%: only 2 points from 8%
    inputs = dcf.choose_inputs(load(payload))
    assert inputs.growth == Decimal("0.08")
    assert "baseline" in inputs.reasons[0]


def test_revenue_falling_twice_sets_growth_to_three_percent(company_payload):
    payload = copy.deepcopy(company_payload)
    payload["years"][0]["revenue"] = "1000.00"
    payload["years"][1]["revenue"] = "900.00"
    payload["years"][2]["revenue"] = "800.00"
    inputs = dcf.choose_inputs(load(payload))
    assert inputs.growth == Decimal("0.03")
    assert "revenue fell in both latest years" in inputs.reasons[0]


def test_high_leverage_with_falling_fcf_raises_the_discount_rate(company_payload):
    payload = copy.deepcopy(company_payload)
    payload["years"][2]["total_debt"] = "4000.00"  # debt / equity 3.6
    payload["years"][2]["free_cash_flow"] = "100.00"  # below the prior 110
    inputs = dcf.choose_inputs(load(payload))
    assert inputs.discount == Decimal("0.10")
    assert "debt/equity 3.64 is above 3.0 and FCF fell" in inputs.reasons[1]


def test_fixture_dcf_value_is_hand_worked(company_payload):
    # FCF 130, growth 12%, discount 9%, terminal 3%. Explicit PV about 705.68 (705.681), terminal PV about 2556.15.
    # Enterprise value about 3261.83. Net debt 360 - 190 = 170. Equity 3091.83 over 100 shares = 30.92.
    # Hand check (27 Nov): DESIGN.md section 12, "Hand check of the golden values", shows every step.
    result = dcf.dcf_value(Decimal("130"), Decimal("170"), Decimal("100"),
                           Decimal("0.12"), Decimal("0.09"), Decimal("0.03"))
    assert result.per_share == Decimal("30.92")
    assert Decimal("0.75") < result.terminal_share < Decimal("0.80")  # the site: about three-quarters


def test_zero_growth_identity_gives_fcf_over_rate_minus_net_debt():
    # With growth 0 and terminal 0, EV = FCF / rate exactly: 100 / 0.10 = 1000. Equity 1000 - 200 = 800.
    result = dcf.dcf_value(Decimal("100"), Decimal("200"), Decimal("100"),
                           Decimal("0"), Decimal("0.10"), Decimal("0"))
    assert result.per_share == Decimal("8.00")


def test_terminal_growth_above_three_percent_is_refused():
    with pytest.raises(ValueError, match="3% cap"):
        dcf.dcf_value(Decimal("100"), Decimal("0"), Decimal("100"), Decimal("0.05"), Decimal("0.09"), Decimal("0.04"))


def test_discount_must_exceed_terminal_growth():
    with pytest.raises(ValueError, match="above terminal growth"):
        dcf.dcf_value(Decimal("100"), Decimal("0"), Decimal("100"), Decimal("0.05"), Decimal("0.03"), Decimal("0.03"))


def test_bear_base_bull_are_ordered(company_payload):
    scenario = dcf.scenarios(load(company_payload))
    assert scenario["bear"].per_share < scenario["base"].per_share < scenario["bull"].per_share


def test_scenarios_need_market_data(company_payload):
    payload = copy.deepcopy(company_payload)
    del payload["market"]
    with pytest.raises(MissingInputError):
        dcf.scenarios(load(payload))


def test_upside_is_intrinsic_over_price_minus_one():
    assert dcf.upside_pct(Decimal("30.92"), Decimal("30")) == Decimal("3.1")  # 3.07 percent, 1 dp
