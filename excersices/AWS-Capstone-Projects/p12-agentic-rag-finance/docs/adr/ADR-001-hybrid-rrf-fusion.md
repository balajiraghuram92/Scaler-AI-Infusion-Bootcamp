# ADR-001: Fuse BM25 and vector rankings with reciprocal rank fusion

**Status:** Accepted (design). Untested.

## Context

Policies contain exact terms ("2 business days", "Chief Compliance Officer", "7 years") that keyword search finds reliably. They also contain paraphrases ("triaged within two business days") that vector search finds better. BM25 scores and cosine similarities are on different scales, and the scale changes from query to query. A weighted sum would need tuning for each corpus.

## Decision

Rank the top candidates from each signal (pool of 10 each), then fuse with RRF: each list adds `1 / (60 + rank)` for every chunk it contains. Rank starts at 0, as on the site, so first place adds 1/60 and 2nd plus 3rd in two lists adds 1/61 + 1/62. Ties are broken by `chunk_id`, so the same question always gives the same order. (Before the fix pass, rank started at 1. The order of results is the same; only the scores changed.)

BM25 keeps decimal numbers as one token (`1.18`, not `1` and `18`), so a finance figure can be found by keyword search (`app/retrieval/bm25.py`).

## Alternatives

- **Weighted sum after min-max normalisation.** Needs a weight per corpus, and min-max scores change with every query.
- **Vector only.** Misses exact clause numbers and rare terms such as "wash".
- **Cross-encoder re-ranker.** Probably better, but adds a model call per candidate and a new dependency. Left for a later phase.

## Consequences

- No per-corpus tuning beyond `k` and the pool size.
- Score magnitude is lost. A `score` of 0.03 cannot be read as "very confident".
- A chunk ranked first by only one signal can still lose to a chunk ranked second by both.

## Evidence

- `tests/test_retrieval.py` checks the BM25 top hit for "wash trade" and the hybrid top hit for the fixture question. It also checks that RRF rewards agreement. These are offline ordering checks, not recall measurements.
- Recall@4 on the labelled live set is the real measure (phase P8). Trip Buddy's `eval_rag.py` shows Hybrid RRF beat each single signal on its 18 labelled queries; that result was not re-run here.
