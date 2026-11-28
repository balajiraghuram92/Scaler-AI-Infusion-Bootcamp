"""Market adapter: the stub answers for its one ticker, and a failing source becomes a warning, not a crash."""

from decimal import Decimal

import pytest

from app.finance.fixtures_io import load_price
from app.market.base import MarketDataError, PriceQuote
from app.market.stub_source import StubMarketSource
from tests.helpers import FIXTURES


class BrokenSource:
    """Simulates a rate-limited or unreachable price source."""

    def latest_price(self, ticker: str) -> PriceQuote:
        raise MarketDataError("rate limited (simulated)")


def test_stub_returns_the_fixture_quote():
    quote = StubMarketSource(load_price(FIXTURES)).latest_price("BHLX")
    assert quote.price == Decimal("48.25")
    assert quote.source == "stub"


def test_stub_rejects_another_ticker():
    with pytest.raises(MarketDataError):
        StubMarketSource(load_price(FIXTURES)).latest_price("ZZZZ")


def test_source_failure_becomes_a_warning_and_the_run_continues():
    # Imported here, not at the top: this test needs the P3 graph, and the stub tests above must collect at P2.
    from app.graph import load_company
    from app.memory.store import InMemoryEpisodicStore

    update = load_company(
        {"ticker": "BHLX", "as_of": "2026-11-20"},
        {"configurable": {"user_id": "user-a"}},
        data_dir=FIXTURES,
        market=BrokenSource(),
        store=InMemoryEpisodicStore(),
    )
    assert update["price"] is None
    assert update["warnings"] == ["price unavailable: rate limited (simulated)"]
    assert update["transcript"].startswith("Blue Harbor")
