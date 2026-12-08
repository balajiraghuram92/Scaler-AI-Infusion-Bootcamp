"""Market adapter stub tests (graph failure warning test added in Turn 2 alongside graph.py)."""

from decimal import Decimal

import pytest

from bots.finance_agent.finance.fixtures_io import load_price
from bots.finance_agent.market.base import MarketDataError
from bots.finance_agent.market.stub_source import StubMarketSource
from tests.finance_agent.helpers import FIXTURES


def test_stub_returns_the_fixture_quote() -> None:
    quote = StubMarketSource(load_price(FIXTURES)).latest_price("BHLX")
    assert quote.price == Decimal("48.25")
    assert quote.source == "stub"


def test_stub_rejects_another_ticker() -> None:
    with pytest.raises(MarketDataError):
        StubMarketSource(load_price(FIXTURES)).latest_price("ZZZZ")
