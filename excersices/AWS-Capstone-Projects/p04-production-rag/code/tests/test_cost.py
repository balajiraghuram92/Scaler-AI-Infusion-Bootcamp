"""Cost and config: Decimal maths, token-source handling, and fail-fast pricing configuration."""

from decimal import Decimal

import pytest

from app.config import load_pricing
from app.cost import Pricing, Usage, add_usage, invoke_with_usage, query_cost_usd
from tests.fakes import PRICING, ScriptedChatModel


def test_cost_is_an_exact_decimal() -> None:
    # 1000 input tokens at 3.00 per million, plus 500 output tokens at 15.00 per million.
    cost = query_cost_usd(Usage(tokens_in=1000, tokens_out=500, source="provider"), PRICING)
    assert isinstance(cost, Decimal)
    assert cost == Decimal("0.0105")


def test_cost_rounds_to_six_places() -> None:
    assert query_cost_usd(Usage(tokens_in=1, tokens_out=0, source="provider"), PRICING) == Decimal("0.000003")


def test_no_usage_costs_nothing() -> None:
    assert query_cost_usd(Usage(), PRICING) == Decimal("0")


def test_add_usage_marks_mixed_sources_as_estimate() -> None:
    merged = add_usage(Usage(10, 5, "provider"), Usage(3, 2, "estimate"))
    assert (merged.tokens_in, merged.tokens_out, merged.source) == (13, 7, "estimate")
    assert add_usage(Usage(), Usage(4, 4, "provider")).source == "provider"


def test_invoke_with_usage_estimates_when_the_model_reports_none() -> None:
    llm = ScriptedChatModel(responder=lambda _p: "one two three")
    text, usage = invoke_with_usage(llm, "a b c d")
    assert text == "one two three"
    assert usage.source == "estimate"
    assert (usage.tokens_in, usage.tokens_out) == (4, 3)


def test_load_pricing_fails_fast_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RAG_PRICE_INPUT_PER_MTOK", raising=False)
    monkeypatch.delenv("RAG_PRICE_OUTPUT_PER_MTOK", raising=False)
    with pytest.raises(ValueError, match="RAG_PRICE_INPUT_PER_MTOK"):
        load_pricing()


def test_load_pricing_reads_decimal_strings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAG_PRICE_INPUT_PER_MTOK", "3.00")
    monkeypatch.setenv("RAG_PRICE_OUTPUT_PER_MTOK", "15.00")
    assert load_pricing() == Pricing(Decimal("3.00"), Decimal("15.00"))
