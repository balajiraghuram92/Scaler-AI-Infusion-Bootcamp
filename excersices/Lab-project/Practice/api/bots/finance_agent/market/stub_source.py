"""Fixture-backed price source for tests and offline demos. It knows exactly one ticker."""

from bots.finance_agent.market.base import MarketDataError, PriceQuote


class StubMarketSource:
    def __init__(self, quote: PriceQuote) -> None:
        self._quote = quote

    def latest_price(self, ticker: str) -> PriceQuote:
        if ticker != self._quote.ticker:
            raise MarketDataError(f"stub has no price for {ticker}")
        return self._quote
