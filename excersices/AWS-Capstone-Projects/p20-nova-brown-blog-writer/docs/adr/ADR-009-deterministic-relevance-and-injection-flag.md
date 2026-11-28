# ADR-009: Deterministic relevance score and an instruction-text flag, instead of LLM scoring

**Status:** Accepted (27 Nov 2026, fix pass; relevance revised in the open-items pass, same day). Not run.

## Context
The site asks Nova to score every search result for trust, authority and relevance, and to keep only the good ones. It also says scraped pages are untrusted input.

## Decision
- Trust and authority: the domain allowlist and freshness window in `filter_trusted` (one authority tier, as before).
- Relevance, version 2 (open-items pass): `relevance(query, hit)` in `app/tools/relevance.py`. Words are lower-cased, stopwords are dropped, and each word is folded to one form: a plural "s" is removed, and a small lexicon maps "function" to "tool", "calling" to "call" and "planning" to "plan". The score is `(matched words + 0.5 * matched two-word phrases) / (query words + 0.5 * query phrases)`, from 0.0 to 1.0.
- Relevance threshold: `RELEVANCE_MIN` (0.15, in `app/config.py`). Hits below it are dropped.
- Version 1 (fix pass) was the share of query words found in the hit. It missed "reports" against "report" and "tool" against "function". Version 2 keeps the same threshold.
- Injection: `flag_instruction_text` in `app/tools/injection.py` matches four obvious patterns. A matching hit is dropped with reason `instruction-like text`.
- Scrape choice: `select_for_scrape` takes the best hit per domain first, then the rest, up to five.

## Alternatives
- LLM relevance score per hit: more accurate, but one more call per hit, and not repeatable offline. Kept for the judge stage, not for filtering.
- Embeddings with a fake embedder: offline, but the fake gives no signal to test. Not built.
- A per-domain authority tier: needs data the learner has not supplied. Open item.

## Consequences
- Deterministic and testable with hand-computed numbers (`tests/test_scoring.py`: 1.0, 2/5.5 and 1/7 for the three planner queries against the fixture hit).
- The lexicon is domain-specific and short. A word outside it still needs an exact form. Adding words is a code change, reviewed like any other.
- The threshold did not move. The round-3 query for the fixture hit now scores 1/7 (about 0.14), below 0.15, so that hit is dropped in round 3. Rounds 1 and 2 still keep it, so the fixture run is unchanged.
- The injection flag is a heuristic. It is one layer of three (DESIGN section 9).

## Evidence
Offline: `tests/test_scoring.py` (word forms, phrases, the three hand-computed scores), `tests/test_trusted_filter.py`, `tests/test_nova_rounds.py` (the S1 and S2 sources still appear after three rounds). Not checked on real search results.
