"""The hedge task and its arithmetic. Numbers are the site's illustrative example, not live data. Money is Decimal."""

from decimal import Decimal

from pydantic import BaseModel, Field

SHARES_PER_CONTRACT = 100  # one US equity option contract covers 100 shares


class HedgeTask(BaseModel):
    portfolio: str
    scenario: str
    shares: int = Field(gt=0)
    price: Decimal = Field(gt=0)  # dollars per share, illustrative

    @property
    def position_value(self) -> Decimal:
        return self.shares * self.price


def contracts_needed(shares: int) -> int:
    """Option contracts that cover a share count. A partial lot is refused, because a contract cannot cover part of 100 shares."""
    if shares <= 0 or shares % SHARES_PER_CONTRACT:
        raise ValueError(f"a share count must be a whole number of {SHARES_PER_CONTRACT}-share contracts")
    return shares // SHARES_PER_CONTRACT


NVDA_HEDGE = HedgeTask(
    portfolio="5,000 shares of NVDA held outright (about $5M, a concentrated single-name position)",
    scenario="NVDA reports earnings tonight after the close; weekly implied volatility is elevated",
    shares=5000,
    price=Decimal("1000"),
)
