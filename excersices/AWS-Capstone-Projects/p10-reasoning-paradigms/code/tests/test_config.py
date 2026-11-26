"""Price config: placeholder labels, refusals, and Decimal cost maths."""

import json
from decimal import Decimal

import pytest

from app.config import Prices, estimate_cost, load_prices


def test_shipped_prices_are_labelled_placeholders() -> None:
    assert "PLACEHOLDER" in load_prices().label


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
