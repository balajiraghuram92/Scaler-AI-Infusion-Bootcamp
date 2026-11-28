"""Price config: reference-price labels, refusals, and Decimal cost maths."""

import json
from decimal import Decimal

import pytest

from app.config import Prices, estimate_cost, load_prices


def test_shipped_prices_are_labelled_reference_assumptions() -> None:
    label = load_prices().label
    assert "reference assumptions" in label and "Decided 28 Nov" in label


def test_shipped_prices_match_the_cheap_tier_rate_card() -> None:
    # DESIGN section 12 (decided 28 Nov): USD 1.00 and 5.00 per million tokens = 0.00100 and 0.00500 per 1K.
    prices = load_prices()
    assert prices.input_per_1k == Decimal("0.00100")
    assert prices.output_per_1k == Decimal("0.00500")


def test_missing_price_file_is_refused(tmp_path) -> None:
    with pytest.raises(ValueError, match="not found"):
        load_prices(tmp_path / "missing.json")


def test_negative_price_is_refused(tmp_path) -> None:
    path = tmp_path / "prices.json"
    path.write_text(
        json.dumps({"label": "x", "currency": "USD", "input_per_1k": "-0.001", "output_per_1k": "0.005"}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="invalid"):
        load_prices(path)


def test_estimate_cost_uses_decimal() -> None:
    prices = Prices(
        label="test",
        currency="USD",
        input_per_1k=Decimal("0.001"),
        output_per_1k=Decimal("0.005"),
    )
    assert estimate_cost(1000, 2000, prices) == Decimal("0.011")
