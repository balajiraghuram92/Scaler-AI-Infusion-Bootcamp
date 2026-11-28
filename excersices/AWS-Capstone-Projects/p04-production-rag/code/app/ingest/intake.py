"""Document intake for the API: validate, de-duplicate, store the original, queue the job, and delete.

The upload request returns as soon as the job is queued (202). Indexing happens in the worker.
"""

import re
from pathlib import Path

from app.ingest.blobs import LocalBlobStore
from app.ingest.jobs import JobRecord, JobRepository, JobStatus
from app.ingest.queue import PRIORITIES, JobQueue
from app.ingest.upload import validate_upload
from app.retrieval.store import ChunkStore


def _slug(stem: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")[:40] or "doc"


class DocumentIntake:
    def __init__(self, jobs: JobRepository, queue: JobQueue, blobs: LocalBlobStore, store: ChunkStore) -> None:
        self._jobs = jobs
        self._queue = queue
        self._blobs = blobs
        self._store = store

    def submit(
        self,
        tenant_id: str,
        filename: str,
        data: bytes,
        access: frozenset[str],
        doc_status: str = "active",
        priority: str = "interactive",
    ) -> tuple[JobRecord, bool]:
        """Return (job, duplicate). The same bytes in the same tenant return the existing job."""
        if priority not in PRIORITIES:
            raise ValueError(f"priority must be one of {', '.join(PRIORITIES)}")
        if doc_status not in ("active", "archived"):
            raise ValueError("status must be active or archived")
        info = validate_upload(filename, data)
        existing = self._jobs.find_by_hash(tenant_id, info.sha256)
        if existing is not None:
            return existing, True
        doc_id = f"{_slug(Path(filename).stem)}-{info.sha256[:8]}"
        path = self._blobs.save(tenant_id, info.sha256, filename, data)
        record = JobRecord(
            tenant_id=tenant_id,
            doc_id=doc_id,
            filename=filename,
            sha256=info.sha256,
            blob_path=str(path),
            access=tuple(sorted(access)),
            doc_status=doc_status,
            priority=priority,
            status=JobStatus.QUEUED,
        )
        self._jobs.create(record)
        self._queue.push((tenant_id, doc_id), priority=priority)
        return record, False

    def status(self, tenant_id: str, doc_id: str) -> JobRecord | None:
        return self._jobs.get(tenant_id, doc_id)

    def delete(self, tenant_id: str, doc_id: str) -> int:
        """Remove the document's chunks and its job. Returns the number of chunks removed."""
        removed = self._store.delete_document(tenant_id, doc_id)
        self._jobs.remove(tenant_id, doc_id)
        return removed
