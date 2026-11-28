"""Per-question cost in Decimal. The prices here are fictional numbers for arithmetic only; real prices come from .env."""

from decimal import Decimal

import pytest

from app.evaluation.cost import PRICE_IN_NAME, PRICE_OUT_NAME, cost_inr, price_from_env, result_cost_inr, within_cap
from app.schemas import Result

PRICE_IN = Decimal("100")  # fictional INR per million input tokens
PRICE_OUT = Decimal("400")  # fictional INR per million output tokens


def test_cost_is_decimal_arithmetic_per_million_tokens():
    # (1000 * 100 + 150 * 400) / 1,000,000 = 0.16
    assert cost_inr(1000, 150, PRICE_IN, PRICE_OUT) == Decimal("0.16")


def test_negative_tokens_or_prices_are_rejected():
    with pytest.raises(ValueError):
        cost_inr(-1, 0, PRICE_IN, PRICE_OUT)
    with pytest.raises(ValueError):
        cost_inr(1, 1, Decimal("-1"), PRICE_OUT)


def test_result_cost_uses_the_estimated_tokens_on_the_result():
    result = Result(pattern="x", question="q", answer="a", est_input_tokens=1000, est_output_tokens=150)
    assert result_cost_inr(result, PRICE_IN, PRICE_OUT) == Decimal("0.16")


def test_the_cap_is_inclusive_and_checked_in_decimal():
    assert within_cap(Decimal("1"))
    assert within_cap(Decimal("0.9999"))
    assert not within_cap(Decimal("1.0001"))


def test_nine_worst_case_calls_on_fictional_prices_exceed_the_cap():
    # Pattern 9 uses at most 9 model calls (8 steps and the answer). 9 x (1000 in, 150 out) = 1.44 at these prices.
    assert not within_cap(cost_inr(9 * 1000, 9 * 150, PRICE_IN, PRICE_OUT))


def test_prices_are_read_from_the_environment(monkeypatch):
    monkeypatch.setenv(PRICE_IN_NAME, "100")
    monkeypatch.setenv(PRICE_OUT_NAME, "400")
    assert price_from_env() == (Decimal("100"), Decimal("400"))


def test_missing_price_fails_fast_and_names_the_variable(monkeypatch):
    monkeypatch.delenv(PRICE_IN_NAME, raising=False)
    monkeypatch.setenv(PRICE_OUT_NAME, "400")
    with pytest.raises(ValueError, match=PRICE_IN_NAME):
        price_from_env()
