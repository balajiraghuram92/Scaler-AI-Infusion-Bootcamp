"""The AAPL facts for the thesis task (site 6.2). The site's worked numbers: illustrative, not live data, not advice."""

from decimal import Decimal

FACTS_TEXT = """----- AAPL (illustrative) -----
Revenue FY2023: $383B (+2% YoY)
Services Revenue: $78B (+16% YoY), Gross Margin ~70%
Net Income: $97B
P/E (forward): 28x | EV/EBITDA: 22x
Cash and Equivalents: $62B | Net Debt: -$52B (net cash)"""

# The figures a thesis may claim, with the source value for each. Net cash is $52B: the $62B is cash, not net cash.
SOURCE: dict[str, Decimal] = {
    "revenue_bn": Decimal("383"),
    "services_revenue_bn": Decimal("78"),
    "net_income_bn": Decimal("97"),
    "forward_pe": Decimal("28"),
    "ev_ebitda": Decimal("22"),
    "cash_equivalents_bn": Decimal("62"),
    "net_cash_bn": Decimal("52"),
}
