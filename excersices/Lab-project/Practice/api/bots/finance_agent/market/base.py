"""Market data port. Any price source (yfinance, a stub, a paid API) implements latest_price."""

import datetime
from decimal import Decimal
from typing import Literal, Protocol

from pydantic import BaseModel


class MarketDataError(RuntimeError):
    """A price could not be fetched. The graph turns this into a warning, not a crash."""


class PriceQuote(BaseModel):
    ticker: str
    price: Decimal
    currency: str
    as_of: datetime.date
    source: Literal["stub", "yfinance"]


class MarketDataSource(Protocol):
    def latest_price(self, ticker: str) -> PriceQuote: ...
