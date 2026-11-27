# ADR-006: BM25 in plain Python, RRF over ranks, source filter before ranking (docs tutor)

Status: accepted (27 Nov 2026). Site scope, retrieval.

## Context

The site asks for vector search plus BM25 keyword search, fused with Reciprocal Rank Fusion
(k = 60), filtered to the learner's sources, and cut to a token budget. Exact names such as
`lora_alpha` and `SFTConfig` must match exactly, which embeddings do not guarantee.

## Decision

- BM25 (k1 1.5, b 0.75) written in app/search/bm25.py, about 60 lines, no dependency.
  Tokens keep snake_case names whole. No stemming.
- Keyword search runs in memory over every chunk's search_text. The vector side is pgvector (ADR-001).
- RRF in app/search/fusion.py, k = 60, positions only.
- The source filter runs before the top-N cut in both lists (app/search/bm25.py, app/search/doc_index.py).
- The token budget (4,000) keeps passages in rank order and skips any that do not fit.

## Alternatives

| Option | Why not |
|---|---|
| `rank_bm25` (the site's choice) | Adds a dependency for about 40 lines of scoring that the learner should be able to read. The scores are the same formula. |
| Postgres full-text (`tsvector`, used in the lesson extension) | Different stemming and ranking; the site asks for BM25. The lesson keeps its own grade on purpose (ADR-003). |
| Weighted sum of normalised scores | Needs tuning for each corpus. RRF uses only ranks (site, Q3 in section 18). |

## Consequences

- Good: each step is a small pure function with a unit test, including the BM25-rescue case.
- Cost: BM25 loads every chunk into memory at start (about 1,100 chunks on the site's corpus; fine at this size).
- Cost: scores differ from `rank_bm25` in tie-breaking; no test depends on the exact score.

## When to revisit

- The corpus passes about 50,000 chunks: move keyword search into Postgres or a search service.
- Stretch goal reranker (site section 12): add it after `search/fusion.py`.
