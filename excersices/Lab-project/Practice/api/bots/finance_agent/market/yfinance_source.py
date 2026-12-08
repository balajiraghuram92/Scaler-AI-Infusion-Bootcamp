"""yfinance adapter. yfinance is unofficial and can rate-limit or change, so it sits behind MarketDataSource.

Tests never call this class. Live use is optional.
"""

from decimal import ROUND_HALF_EVEN, Decimal

from bots.finance_agent.market.base import MarketDataError, PriceQuote


class YFinanceSource:
    def __init__(self, currency: str = "USD") -> None:
        # yfinance does not guarantee a currency field for every symbol, so the caller sets it.
        self._currency = currency

    def latest_price(self, ticker: str) -> PriceQuote:
        try:
            import yfinance  # imported here so the package imports without yfinance installed

            history = yfinance.Ticker(ticker).history(period="5d")
        except Exception as exc:  # network error, rate limit, bad symbol
            raise MarketDataError(f"yfinance request failed for {ticker}") from exc
        if history.empty:
            raise MarketDataError(f"yfinance returned no rows for {ticker}")
        last = history.iloc[-1]
        return PriceQuote(
            ticker=ticker,
            # str() of the float keeps the decimal digits the feed printed; no float arithmetic on money.
            price=Decimal(str(last["Close"])).quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN),
            currency=self._currency,
            as_of=history.index[-1].date(),
            source="yfinance",
        )
