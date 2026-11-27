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
- A restart loses queued and processing jobs. The chunks already indexed survive, because they are in pgvector. The learner's live test (DESIGN section 9) shows this.
- Retries, back-off, dead-letter and de-duplication are tested offline with a fake clock (`tests/test_worker.py`).
- Target for production: `JobStore` becomes a table with a status column and a unique (tenant, sha256) index; `JobQueue` becomes Azure Service Bus with two queues; `LocalBlobStore` becomes Azure Blob Storage. Those are the three swaps to record in a new ADR when made.
