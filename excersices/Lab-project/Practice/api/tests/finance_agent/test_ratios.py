"""Ratio maths with exact Decimal values, checked by hand and against the fixture.

The defaults in _year() are the fictional FY2024 statement. FY2024 uses a share price of 40.00 and 50 million
shares, so market cap is 2000. FY2025 values are checked in test_fixture_matches_expected_ratios.
"""

import json
from decimal import Decimal

import pytest

from bots.finance_agent.finance.fixtures_io import load_statements
from bots.finance_agent.finance.ratios import (
    RATIO_FUNCS,
    compute_all,
    current_ratio,
    debt_to_equity,
    ev_ebitda,
    gross_margin,
    p_free_cash_flow,
    pe,
    roe,
)
from bots.finance_agent.finance.schemas import YearStatement
from tests.finance_agent.helpers import FIXTURES


def _year(**overrides: Decimal) -> YearStatement:
    base = {
        "revenue": Decimal("1200"),
        "cost_of_revenue": Decimal("720"),
        "operating_income": Decimal("180"),
        "depreciation_amortisation": Decimal("60"),
        "net_income": Decimal("96"),
        "operating_cash_flow": Decimal("120"),
        "free_cash_flow": Decimal("80"),
        "total_assets": Decimal("1600"),
        "shareholders_equity": Decimal("800"),
        "total_debt": Decimal("400"),
        "cash_and_equivalents": Decimal("90"),
        "inventory": Decimal("60"),
        "current_assets": Decimal("300"),
        "current_liabilities": Decimal("200"),
        "shares_outstanding": Decimal("50"),
        "share_price": Decimal("40"),
    }
    base.update(overrides)
    return YearStatement(**base)


def test_hand_computed_fy2024_profitability_and_leverage():
    # ROE 96/800, ROA 96/1600, gross (1200-720)/1200, operating 180/1200, net 96/1200, D/E 400/800
    y = _year()
    assert roe(y) == Decimal("0.1200")
    assert RATIO_FUNCS["roa"](y) == Decimal("0.0600")
    assert gross_margin(y) == Decimal("0.4000")
    assert RATIO_FUNCS["operating_margin"](y) == Decimal("0.1500")
    assert RATIO_FUNCS["net_profit_margin"](y) == Decimal("0.0800")
    assert debt_to_equity(y) == Decimal("0.5000")


def test_hand_computed_fy2024_valuation_uses_market_cap_of_2000():
    # market cap 40 x 50 = 2000; EV 2000 + 400 - 90 = 2310; EBITDA 180 + 60 = 240
    y = _year()
    assert pe(y) == Decimal("20.8333")  # 2000 / 96 = 20.83333...
    assert RATIO_FUNCS["pb"](y) == Decimal("2.5000")
    assert RATIO_FUNCS["p_cash_flow"](y) == Decimal("16.6667")  # 2000 / 120
    assert p_free_cash_flow(y) == Decimal("25.0000")  # 2000 / 80
    assert ev_ebitda(y) == Decimal("9.6250")  # 2310 / 240
    assert RATIO_FUNCS["ev_sales"](y) == Decimal("1.9250")  # 2310 / 1200


def test_hand_computed_fy2024_liquidity():
    y = _year()
    assert current_ratio(y) == Decimal("1.5000")
    assert RATIO_FUNCS["quick_ratio"](y) == Decimal("1.2000")  # (300 - 60) / 200
    assert RATIO_FUNCS["cash_ratio"](y) == Decimal("0.4500")  # 90 / 200
    assert RATIO_FUNCS["working_capital"](y) == Decimal("100.0000")  # 300 - 200, an amount
    assert RATIO_FUNCS["ocf_ratio"](y) == Decimal("0.6000")  # 120 / 200
    assert RATIO_FUNCS["ocf_to_sales"](y) == Decimal("0.1000")  # 120 / 1200


def test_fy2025_roe_rounds_to_four_places():
    # ROE 105/900 = 0.11666... which rounds to 0.1167 at four places
    y = _year(
        revenue=Decimal("1500"),
        cost_of_revenue=Decimal("930"),
        operating_income=Decimal("150"),
        net_income=Decimal("105"),
        total_assets=Decimal("1750"),
        shareholders_equity=Decimal("900"),
        total_debt=Decimal("450"),
        current_assets=Decimal("330"),
        current_liabilities=Decimal("300"),
        inventory=Decimal("60"),
        operating_cash_flow=Decimal("150"),
        free_cash_flow=Decimal("100"),
        share_price=Decimal("48.25"),
    )
    assert roe(y) == Decimal("0.1167")
    assert gross_margin(y) == Decimal("0.3800")
    assert debt_to_equity(y) == Decimal("0.5000")
    assert current_ratio(y) == Decimal("1.1000")
    assert pe(y) == Decimal("22.9762")  # 2412.5 / 105


def test_fixture_matches_expected_ratios():
    expected = json.loads((FIXTURES / "expected_ratios.json").read_text(encoding="utf-8"))
    got = compute_all(load_statements(FIXTURES))
    assert set(RATIO_FUNCS) == set(expected["FY2025"]) == set(expected["FY2024"])  # 18 names in both files
    for year, values in expected.items():
        for name, want in values.items():
            assert got[year][name] == Decimal(want), f"{year} {name}"


@pytest.mark.parametrize(
    ("field", "func"),
    [
        ("shareholders_equity", roe),
        ("current_liabilities", current_ratio),
        ("revenue", gross_margin),
        ("net_income", pe),
        ("operating_cash_flow", RATIO_FUNCS["p_cash_flow"]),
    ],
)
def test_zero_denominator_raises(field, func):
    with pytest.raises(ValueError, match="denominator is zero"):
        func(_year(**{field: Decimal("0")}))
