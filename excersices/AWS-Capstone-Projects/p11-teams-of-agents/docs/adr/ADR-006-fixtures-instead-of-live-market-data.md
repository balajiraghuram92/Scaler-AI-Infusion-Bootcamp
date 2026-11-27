# ADR-006: Committed fixtures instead of live market data for every test and lab

- **Status:** Accepted for the code as written. Not yet run. Live adapters are open.
- **Date:** 27 Nov 2026
- **Code:** `tests/fixtures/health_companies.json`, `tests/fixtures/backtest_prices.json`; `app/backtest/harness.py`

## Context

The site's labs fetch live data with yfinance (fundamentals, prices, news, VIX, 10-year yield). Live data changes between runs, needs a network, and is not point-in-time: `Ticker.info` and `.news` return today's values even when a backtest pretends to be in the past.

## Decision

1. Every test and every free demo reads fictional fixtures. Names, tickers and numbers are invented and labelled as fictional in each file's `_note`.
2. The backtest harness takes prices as an argument and passes `as_of` to every decision. With fixtures, point-in-time holds by construction.
3. Live adapters (yfinance, news, macro feeds) are not written. They are open items (DESIGN section 12, item 11). When written, each must take `as_of` and must be tested offline with a fixture.

## Alternatives considered

- **yfinance in the tests.** Slow, flaky, and it would make the backtest look at today's data.
- **Recorded live responses.** Better than live, but they still need a point-in-time check and a licence review before commit.

## Consequences

- The health and backtest results are about the code, not about any real company. The fixtures are not market data (their `_note` says so).
- The live committee cannot yet be backtested honestly. The DESIGN section 0 row for point-in-time data stays open.
