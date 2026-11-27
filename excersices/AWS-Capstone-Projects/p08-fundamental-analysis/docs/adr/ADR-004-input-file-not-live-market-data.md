# ADR-004: A company file as the input in v1, not live Yahoo Finance data

- Status: Accepted, 27 Nov 2026 (fix pass)
- Scope: p08 fundamental analysis, the data source for every tool and lens.

## Context

The site's tools fetch statements, prices, peers and news live through `yfinance`, which reads Yahoo Finance. Its row names differ by company, and the site's own code has fallback names to cope (`_extract_row`). Its numbers change between runs, so the site warns that its samples will differ. Offline tests must give the same answer every time, and the offline suite must run with no network.

## Decision

1. **v1 reads one company file.** The payload has named fields (`YearStatement`, `MarketData`, `PeerMultiples`, `NewsItem`) and money as strings. Each lens reads the fields it needs.
2. **No live fetch in v1.** The four financial tools, the two valuation tools and the two news tools of the site map to the file contract (DESIGN §4 and the scope table, rows 14 to 17, 32, 41).
3. **The swap is recorded.** A later phase (P13, stage 13.1) adds a fetch that writes the same payload. The lenses do not change.
4. **Fictional data only.** The fixtures carry a fictional company, a fictional peer block and six fictional headlines. None of them are Yahoo values, so no live number is copied into the repo (DESIGN N6).

## Alternatives considered

| Option | Why not |
|---|---|
| `yfinance` in the offline path | Network in the tests, and numbers that change between runs. Breaks N4 and N7. |
| Live fetch with a recorded cassette | Possible later. A cassette is still a copy of third-party data in the repo. |
| A paid vendor (Financial Modeling Prep, Polygon, as the site suggests) | Paid services we cannot fake offline. Learner decision, later. |

## Consequences

- The site's `_extract_row` fallback names are not needed, because the contract names each field.
- Any live source must map its fields to the contract, and its units (millions, percent or ratio) must match. The DESIGN §12 item 2 question covers this.
- The site's Apple sample ($133.92 DCF) cannot be reproduced offline, so the scope table marks it out of scope.

## Revisit when

- A licensed data feed is chosen. Write its ADR, and make the mapping a tested function.
