"""Golden values from the fictional fixture, plus the failure cases for each metric builder. Offline."""

import copy
from decimal import Decimal

import pytest

from app import metrics, stance
from app.schemas import CompanyFinancials, MissingInputError


def load(payload: dict) -> CompanyFinancials:
    return CompanyFinancials.model_validate(payload)


def test_fixture_is_a_valid_three_year_company(company_payload):
    f = load(company_payload)
    assert [y.fiscal_year for y in f.years] == [2023, 2024, 2025]
    assert f.market is not None


def test_golden_ratio_metrics(company_payload):
    m = metrics.ratio_metrics(load(company_payload))
    assert m["gross_margin"] == Decimal("0.4000")  # (1210 - 726) / 1210
    assert m["operating_margin"] == Decimal("0.2000")  # 242 / 1210
    assert m["roe"] == Decimal("0.1500")  # 165 / 1100
    assert m["net_margin"] == Decimal("0.1364")  # 165 / 1210
    assert m["operating_margin_change"] == Decimal("0.0000")  # 20 percent in both years: no change
    assert stance.ratio_stance(m) == stance.POSITIVE


def test_golden_growth_metrics(company_payload):
    m = metrics.growth_metrics(load(company_payload))
    assert m["revenue_cagr"] == Decimal("0.1000")  # (1210 / 1000) ** (1/2) - 1
    assert m["revenue_growth_latest_year"] == Decimal("0.1000")  # (1210 - 1100) / 1100
    assert m["eps_cagr"] == Decimal("0.0818")  # (1.65 / 1.41) ** (1/2) - 1 = 0.08176, about 8.2 percent
    assert stance.growth_stance(m) == stance.POSITIVE


def test_golden_valuation_metrics(company_payload):
    m = metrics.valuation_metrics(load(company_payload))
    assert m["market_cap"] == Decimal("3000.00")  # 30.00 x 100
    assert m["pe"] == Decimal("18.18")  # 30 / 1.65
    assert m["ev_to_ebitda"] == Decimal("10.50")  # (3000 + 360 - 190) / (242 + 60)
    assert m["price_to_book"] == Decimal("2.73")  # 3000 / 1100
    assert m["enterprise_value"] == Decimal("3170.00")  # 3000 + 360 - 190
    assert m["price_to_sales"] == Decimal("2.48")  # 3000 / 1210
    assert m["fcf_yield"] == Decimal("0.0433")  # 130 / 3000
    assert stance.valuation_stance(m) == stance.NEUTRAL


def test_golden_risk_metrics(company_payload):
    m = metrics.risk_metrics(load(company_payload))
    assert m["debt_to_equity"] == Decimal("0.3273")  # 360 / 1100
    assert m["interest_cover"] == Decimal("11")  # 242 / 22
    assert m["fcf_conversion"] == Decimal("0.7879")  # 130 / 165
    assert m["quality_score"] == Decimal("84.4")
    assert stance.risk_stance(m) == stance.POSITIVE


def test_missing_market_data_is_a_missing_input(company_payload):
    payload = copy.deepcopy(company_payload)
    del payload["market"]
    with pytest.raises(MissingInputError):
        metrics.valuation_metrics(load(payload))


def test_negative_eps_makes_eps_cagr_undefined(company_payload):
    payload = copy.deepcopy(company_payload)
    payload["years"][-1]["eps_diluted"] = "-0.50"
    with pytest.raises(ValueError):
        metrics.growth_metrics(load(payload))


def test_years_must_be_ascending(company_payload):
    payload = copy.deepcopy(company_payload)
    payload["years"].reverse()
    with pytest.raises(ValueError):  # pydantic ValidationError is a ValueError
        load(payload)


def test_money_as_a_json_number_is_refused(company_payload):
    payload = copy.deepcopy(company_payload)
    payload["years"][-1]["revenue"] = 1210.0  # a bare JSON number arrives as a float
    with pytest.raises(ValueError):
        load(payload)
