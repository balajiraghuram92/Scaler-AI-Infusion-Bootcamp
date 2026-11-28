# ADR-001: Read-through cache with per-key single-flight

**Status:** accepted (design). Code in `code/app/cache.py` and `code/app/lesson_service.py`.

## Context

`GET /lessons` is the hottest read: about 116 QPS on average and 347 at peak (DESIGN section 11). Content is approved text per `(lesson_id, level, version)`. A cold key must not cause a stampede of identical DB loads or identical LLM calls.

## Options

1. **Write-through:** write the cache on every approval. Fast reads, but every writer must know every reader's cache. Easy to miss a path.
2. **Cache-aside without locks:** every miss hits the DB. A cold key with 20 concurrent requests causes 20 loads.
3. **Read-through with a per-key lock (chosen):** the first miss loads; concurrent misses wait on the same lock and then read the cache.
4. **Global lock:** simple, but it serialises unrelated keys and makes the catalogue one queue.

## Decision

Use option 3. Two caches, one class:

- Pointer cache `(lesson_id, level) -> version`, TTL 300 s. Invalidated on approve or reject in this process.
- Content cache `(lesson_id, level, version) -> body`, TTL 3600 s. Never invalidated, because a version is immutable.

Each cache has a per-key `asyncio.Lock` and an epoch counter. `invalidate` bumps the epoch, so a load that started before the invalidation does not store its stale result.

## Consequences

- Cold-key stampede of 20 gives 1 DB load in one process (test: `test_cache.py::test_stampede_single_load`).
- A failed load is not cached. The next waiter retries. A persistent failure on the generation path is cached for 30 s by the outcome cache (ADR-002).
- The lock map grows with the number of keys (bounded: about 6,000 content keys). Acceptable here; use an LRU at larger scale.
- The pointer can be stale on other replicas for up to 300 s after an approval. Accepted; Redis or `LISTEN/NOTIFY` is the fix (DESIGN open question 4).
- The cache is per process. The hit-ratio floor (94.2% worst case) depends on that and is written into DESIGN section 11. Cross-replica invalidation is untested, and each replica has its own lock (DESIGN section 12, item 7).
