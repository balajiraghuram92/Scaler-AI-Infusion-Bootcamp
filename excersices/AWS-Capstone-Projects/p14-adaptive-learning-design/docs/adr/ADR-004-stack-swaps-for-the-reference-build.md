# ADR-004: Stack swaps for the reference build (PostgreSQL, in-process queue and playlists)

**Status:** accepted (fix pass, 27 Nov 2026). Code in `code/app/job_queue.py`, `code/app/playlist.py`, `code/app/models.py`, `code/app/models_jobs.py`.

## Context

The site names DynamoDB for progress, Redis for playlists and SQS for queues, with Kinesis Firehose and S3 for the data lake. This project uses the learner's stack: PostgreSQL for data, in-process code for the rest, and Azure instead of AWS where a service is named (repository rule). The site's scale (50 million DAU, about 350,000 RPS at peak, about 90,000 writes a second) cannot run on one process and one PostgreSQL primary. The reference build must still prove the logic.

## Options

1. **Use the AWS services now:** matches the site, but needs live accounts, and the code could not be tested offline.
2. **PostgreSQL and in-process structures, with the swap named (chosen):** the same contracts (atomic pop, conditional claim, TTL, one queue message per batch), tested offline. Each swap has a named target.
3. **Redis from day one:** realistic for playlists, but needs a live server for every test.

## Decision

Option 2. The swaps, each with the contract it keeps:

| Site component | Reference build | Contract kept | Scale path |
|---|---|---|---|
| DynamoDB `lesson_history` (partition user_id, sort session#lesson, 90-day TTL) | `progress_events` table in PostgreSQL | append-only; filter by learner | Sharded write store keyed by learner_id; monthly partitions and an archive job |
| DynamoDB Streams, Kinesis Firehose, S3 Parquet | none | (no lake in this build) | Object-storage archive of old partitions (design only, DESIGN section 7) |
| Redis lists for playlists (LPUSH/LPOP, RDB snapshots) | `PlaylistStore`, a deque under a lock | atomic pop, per-learner key, TTL | Redis lists keyed `playlist:{learner_id}:{level}` (ADR-006) |
| SQS generation queue and results queue | `JobQueue`, a deque under a lock; batch rows are the truth | one message per batch; duplicates harmless | SQS with the same message shape |
| Nightly ingestion from staging to the bank | approval publishes immediately (`approved` is live) | only approved text is served | Keep the nightly job if the bank needs batch checks |
| Redis `SET NX EX` refill lock | `RefillLocks`, a set under a lock | one refill per learner and level | Redis `SET NX EX 60` |

Consequences:

- A restart loses in-memory playlists and queued messages. Batch rows persist, so a sweeper could requeue `queued` batches after a restart. The sweeper is not built; stuck `running` batches are open item 11 in DESIGN. Playlists rebuild through the cold path.
- These structures are per process. Two replicas each have their own queue and playlists, so each replica runs its own worker. This is the same limit as the caches (DESIGN section 12, item 7).
- Tests cover each contract offline (`test_jobs.py`, `test_playlist.py`). No test runs SQS, Redis or DynamoDB.
- Scale is not claimed. DESIGN section 11 states that a single PostgreSQL primary cannot take 90,000 writes a second, so the progress store is the first thing to shard.
