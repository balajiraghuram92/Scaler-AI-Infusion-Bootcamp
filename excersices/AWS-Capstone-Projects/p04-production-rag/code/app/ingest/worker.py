"""Ingest worker: take the next ready job, load its original, index it, and record the outcome.

Every failure is retried with back-off first (the site's behaviour, even for a corrupted file), and
after MAX_ATTEMPTS the job is marked failed with its error. With fail_fast_permanent=True, a
PermanentIngestError skips the retries (off by default). A retry never re-uploads: the original is
still in the blob store. Indexing replaces the document's chunks in one transaction, so a crash in
the middle leaves the old chunks in place (idempotent re-runs).
"""

import logging
from collections.abc import Callable
from pathlib import Path

from langchain_core.embeddings import Embeddings

from app.ingest.errors import PermanentIngestError
from app.ingest.indexer import index_documents
from app.ingest.jobs import BACKOFF_SECONDS, MAX_ATTEMPTS, JobRecord, JobRepository, JobStatus
from app.ingest.loader import doc_url, load_document
from app.ingest.queue import JobKey, JobQueue
from app.obs import log_event
from app.retrieval.store import ChunkStore
from app.schemas import SourceDoc

Loader = Callable[[Path, str], SourceDoc]


def requeue_unfinished(jobs: JobRepository, queue: JobQueue) -> int:
    """After a restart: put every queued or half-processed job back on the in-memory queue.

    The durable table keeps the jobs, the queue does not. Called once at start-up, before the worker thread.
    Returns how many jobs were pushed again.
    """
    count = 0
    for job in jobs.list_unfinished():
        queue.push((job.tenant_id, job.doc_id), priority=job.priority)
        count += 1
    return count


class IngestWorker:
    def __init__(
        self,
        jobs: JobRepository,
        queue: JobQueue,
        store: ChunkStore,
        embeddings: Embeddings,
        embedding_model: str,
        loader: Loader = load_document,
        fail_fast_permanent: bool = False,
    ) -> None:
        self._jobs = jobs
        self._queue = queue
        self._store = store
        self._embeddings = embeddings
        self._model = embedding_model
        self._loader = loader
        # Site behaviour is False: a corrupt file is retried like any other failure (DESIGN section 12, item 17).
        self._fail_fast_permanent = fail_fast_permanent

    def run_next(self) -> bool:
        """Process one ready job. Returns False when the queue has nothing ready."""
        key = self._queue.pop()
        if key is None:
            return False
        tenant_id, doc_id = key
        job = self._jobs.get(tenant_id, doc_id)
        if job is None:  # deleted while it was queued
            return True
        attempts = job.attempts + 1
        self._jobs.update(tenant_id, doc_id, status=JobStatus.PROCESSING, attempts=attempts)
        try:
            doc = self._loader(Path(job.blob_path), tenant_id).model_copy(
                update={
                    "doc_id": doc_id,
                    "url": doc_url(doc_id),  # the id, not the file name, so two uploads never share a URL
                    "access": list(job.access),
                    "status": job.doc_status,
                }
            )
            report = index_documents(self._store, self._embeddings, [doc], self._model)
        except Exception as exc:  # noqa: BLE001 - every failure is retried, then dead-lettered
            self._after_failure(key, job, attempts, exc)
            return True
        self._jobs.update(tenant_id, doc_id, status=JobStatus.INDEXED, chunks=report.chunks, error="")
        log_event("ingest_indexed", tenant_id=tenant_id, doc_id=doc_id, attempts=attempts, chunks=report.chunks)
        return True

    def _after_failure(self, key: JobKey, job: JobRecord, attempts: int, exc: Exception) -> None:
        tenant_id, doc_id = key
        message = f"{type(exc).__name__}: {str(exc)[:200]}"
        permanent = isinstance(exc, PermanentIngestError) and self._fail_fast_permanent
        if attempts >= MAX_ATTEMPTS or permanent:
            self._jobs.update(tenant_id, doc_id, status=JobStatus.FAILED, error=message)
            log_event("ingest_dead_letter", log_level=logging.WARNING, tenant_id=tenant_id, doc_id=doc_id,
                      attempts=attempts, error=message, permanent=permanent)
            return
        self._jobs.update(tenant_id, doc_id, status=JobStatus.QUEUED, error=message)
        self._queue.push(key, priority=job.priority, delay=BACKOFF_SECONDS[attempts - 1])
        log_event("ingest_retry_scheduled", log_level=logging.WARNING, tenant_id=tenant_id, doc_id=doc_id,
                  attempts=attempts, error=message)
