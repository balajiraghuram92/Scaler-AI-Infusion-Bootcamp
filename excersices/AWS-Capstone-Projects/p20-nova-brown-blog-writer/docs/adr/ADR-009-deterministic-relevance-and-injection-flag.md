# ADR-009: Deterministic relevance score and an instruction-text flag, instead of LLM scoring

**Status:** Accepted (27 Nov 2026, fix pass). Not run.

## Context
The site asks Nova to score every search result for trust, authority and relevance, and to keep only the good ones. It also says scraped pages are untrusted input.

## Decision
- Trust and authority: the domain allowlist and freshness window in `filter_trusted` (one authority tier, as before).
- Relevance: `relevance(query, hit)` in `app/tools/relevance.py` is the share of the query's terms found in the hit's title and snippet. Hits below `RELEVANCE_MIN` (0.15, a constant in `app/config.py`) are dropped.
- Injection: `flag_instruction_text` in `app/tools/injection.py` matches four obvious patterns. A matching hit is dropped with reason `instruction-like text`.
- Scrape choice: `select_for_scrape` takes the best hit per domain first, then the rest, up to five.

## Alternatives
- LLM relevance score per hit: more accurate, but one more call per hit, and not repeatable offline. Kept for the Phase 8 judge stage, not for filtering.
- A per-domain authority tier: needs data the learner has not supplied. Open item.

## Consequences
- Deterministic and testable with hand-computed numbers (`test_scoring.py`).
- Relevance by term overlap misses synonyms. The threshold is a known weak point and is listed as an open item.
- The injection flag is a heuristic. It is one layer of three (DESIGN section 9).

## Evidence
Offline: `test_scoring.py`, and the filter tests in `test_trusted_filter.py`. Not checked on real search results.
