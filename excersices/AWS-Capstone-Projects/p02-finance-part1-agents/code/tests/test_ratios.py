"""Ratio maths with exact Decimal values, checked by hand and against the fixture."""

import json
from decimal import Decimal

import pytest

from app.finance.fixtures_io import load_statements
from app.finance.ratios import compute_all, current_ratio, debt_to_equity, gross_margin, roe
from app.finance.schemas import YearStatement
from tests.helpers import FIXTURES


def _year(**overrides: Decimal) -> YearStatement:
    base = {
        "revenue": Decimal("1200"),
        "cost_of_revenue": Decimal("720"),
        "net_income": Decimal("96"),
        "shareholders_equity": Decimal("800"),
        "total_debt": Decimal("400"),
        "current_assets": Decimal("300"),
        "current_liabilities": Decimal("200"),
    }
    base.update(overrides)
    return YearStatement(**base)


def test_hand_computed_fy2024_values():
    # ROE 96/800, gross margin (1200-720)/1200, D/E 400/800, current ratio 300/200
    y = _year()
    assert roe(y) == Decimal("0.1200")
    assert gross_margin(y) == Decimal("0.4000")
    assert debt_to_equity(y) == Decimal("0.5000")
    assert current_ratio(y) == Decimal("1.5000")


def test_fy2025_roe_rounds_to_four_places():
    # ROE 105/900 = 0.11666... which rounds to 0.1167 at four places
    y = _year(
        revenue=Decimal("1500"),
        cost_of_revenue=Decimal("930"),
        net_income=Decimal("105"),
        shareholders_equity=Decimal("900"),
        total_debt=Decimal("450"),
        current_assets=Decimal("330"),
        current_liabilities=Decimal("300"),
    )
    assert roe(y) == Decimal("0.1167")
    assert gross_margin(y) == Decimal("0.3800")
    assert debt_to_equity(y) == Decimal("0.5000")
    assert current_ratio(y) == Decimal("1.1000")


def test_fixture_matches_expected_ratios():
    expected = json.loads((FIXTURES / "expected_ratios.json").read_text(encoding="utf-8"))
    got = compute_all(load_statements(FIXTURES))
    for year, values in expected.items():
        for name, want in values.items():
            assert got[year][name] == Decimal(want), f"{year} {name}"


@pytest.mark.parametrize(
    ("field", "func"),
    [("shareholders_equity", roe), ("current_liabilities", current_ratio), ("revenue", gross_margin)],
)
def test_zero_denominator_raises(field, func):
    with pytest.raises(ValueError, match="denominator is zero"):
        func(_year(**{field: Decimal("0")}))
