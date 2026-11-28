# ADR-005: In-process job queue and local blob folder, behind interfaces

Status: accepted for this reference (27 Nov 2026). Not run. Production replacement not built.

## Context

The course runs ingestion through Redis with RQ, and keeps originals in S3 or MinIO. The learner's stack is Azure (AZURE_REPLACEMENTS.md). A Redis service, an object store and a worker process are all live infrastructure, and none can be tested offline.

## Decision

- Job state lives in `JobStore` (`app/ingest/jobs.py`), an in-memory dict.
- Work waits in `JobQueue` (`app/ingest/queue.py`), two priorities (interactive, bulk), with a per-item delay for back-off. The clock is injected.
- The worker runs as a thread in the API process (`app/main.py`, `_start_worker`).
- Originals are kept by `LocalBlobStore` (`app/ingest/blobs.py`) under `RAG_BLOB_DIR`.

All four are small and sit behind plain Python interfaces, so Redis plus RQ, Azure Service Bus and Azure Blob Storage can replace them without changing the worker logic.

## Consequences

- One process only. Two API replicas would each hold their own job list. This is the main limit of the reference.
- A restart no longer loses jobs (28 Nov): the rows are in `ingest_jobs` and `requeue_unfinished` puts them back on the queue. Live, this is untested until PostgreSQL runs the migration (DESIGN section 9).
- Retries, back-off, dead-letter and de-duplication are tested offline with a fake clock (`tests/test_worker.py`).
- Target for production: the job table is built (28 Nov). `JobQueue` becomes Azure Service Bus with two queues; `LocalBlobStore` becomes Azure Blob Storage. Those are the three swaps to record in a new ADR when made.

## Update 28 Nov: the job rows are durable

The job state moved from memory to the `ingest_jobs` table (`migrations/001_ingest_jobs.sql`, `app/ingest/pg_jobs.py`), behind the `JobRepository` interface. A restart no longer loses a queued job: `requeue_unfinished` pushes the queued and processing rows back onto the in-process queue at start-up. The queue itself stays in memory, so the worker still runs in the API process, and one process is still the limit. The trade-off is one more table to migrate and a second source of truth, which is why the restart test runs against a file database. The move to Redis with RQ or Azure Service Bus is still open, and it needs a live database to test (DESIGN section 12, item 14).
