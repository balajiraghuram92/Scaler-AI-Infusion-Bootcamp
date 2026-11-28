# ADR-006: Ratio inputs come from fictional statements, and prices come from a port with a stub; the LLM never chooses a ticker's data source

**Status:** accepted, 27 Nov 2026

## Context
Lab 2A pulls statements through `financetoolkit` from the Financial Modeling Prep API (free-plan key, per the course setup). Lab 1C lets the LLM choose a ticker and call `yfinance`. Lab 2D fetches minute prices. Real tickers make the output depend on the day, and an LLM that chooses which symbol to price can pick the wrong one.

## Options
1. Keep the course's live pulls and let the model pick tickers.
2. Fictional statements in a fixture; prices behind a `MarketDataSource` port with a stub for tests and an adapter for live use; the ticker comes from the caller's request, not from the model.
3. Fictional statements with no price at all.

## Decision
Option 2. `finance/fixtures_io.py` loads `blue_harbor_statements.json` (two years, 16 fields each). Every ratio is computed in `finance/ratios.py` with `Decimal`, so the expected values can be checked by hand. The ticker is validated by `guards.check_ticker` and passed in the run input. The price comes from `market/base.py` (`latest_price`), with `StubMarketSource` in tests and `YFinanceSource` live. A failed price becomes a warning (DESIGN section 9).

Lab 1C's "the model chooses the tool arguments" is therefore not built as a price tool. The lesson is kept in the memo: the price line shows its as-of date, which is the "lie detector" from the course.

## Consequences
- Every number in the memo is either a fixture value, a computed ratio or a stub price. The offline eval table checks the maths exactly.
- The learner does not get a live price tool in the LLM loop. That is an explicit scope cut, recorded here.
- The fictional statements have no audit trail. Say so in the memo's disclaimer (already there).
