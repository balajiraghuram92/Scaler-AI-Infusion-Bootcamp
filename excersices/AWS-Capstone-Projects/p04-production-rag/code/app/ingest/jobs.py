"""Ingest job records. One record per document; a document is always in exactly one status.

Statuses: uploaded, queued, processing, indexed, failed. A job is retried with back-off (10 s, 30 s,
60 s) and after MAX_ATTEMPTS it stays failed, which is the dead-letter state (site Module 4).

JobRepository is the interface. JobStore (this file) is the in-memory fake used by the tests. PgJobStore
(pg_jobs.py) is the durable table, created by migrations/001_ingest_jobs.sql. Both pass the same contract
tests (tests/test_job_store.py), so the worker and intake never know which one they hold.
"""

from dataclasses import dataclass, replace
from enum import Enum
from typing import Protocol


class JobStatus(str, Enum):
    UPLOADED = "uploaded"
    QUEUED = "queued"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


MAX_ATTEMPTS = 4  # the first try plus three retries
BACKOFF_SECONDS = (10.0, 30.0, 60.0)  # the wait before retry 1, 2 and 3


@dataclass(frozen=True)
class JobRecord:
    tenant_id: str
    doc_id: str
    filename: str
    sha256: str
    blob_path: str
    access: tuple[str, ...]
    doc_status: str
    priority: str
    status: JobStatus = JobStatus.UPLOADED
    attempts: int = 0
    chunks: int = 0
    error: str = ""


class JobRepository(Protocol):
    """What intake and the worker need from job storage. Every call is scoped by tenant_id."""

    def create(self, record: JobRecord) -> JobRecord: ...

    def get(self, tenant_id: str, doc_id: str) -> JobRecord | None: ...

    def find_by_hash(self, tenant_id: str, sha256: str) -> JobRecord | None: ...

    def update(self, tenant_id: str, doc_id: str, **changes: object) -> JobRecord: ...

    def remove(self, tenant_id: str, doc_id: str) -> bool: ...

    def list_unfinished(self) -> list[JobRecord]: ...


UNFINISHED = (JobStatus.QUEUED, JobStatus.PROCESSING)


class JobStore:
    """In-memory fake for the tests. It loses its jobs on restart, which is why production uses PgJobStore."""

    def __init__(self) -> None:
        self._jobs: dict[tuple[str, str], JobRecord] = {}
        self._by_hash: dict[tuple[str, str], str] = {}

    def create(self, record: JobRecord) -> JobRecord:
        key = (record.tenant_id, record.doc_id)
        if key in self._jobs:
            raise ValueError(f"job already exists for {record.doc_id}")
        self._jobs[key] = record
        self._by_hash[(record.tenant_id, record.sha256)] = record.doc_id
        return record

    def get(self, tenant_id: str, doc_id: str) -> JobRecord | None:
        return self._jobs.get((tenant_id, doc_id))

    def find_by_hash(self, tenant_id: str, sha256: str) -> JobRecord | None:
        doc_id = self._by_hash.get((tenant_id, sha256))
        return self._jobs.get((tenant_id, doc_id)) if doc_id else None

    def update(self, tenant_id: str, doc_id: str, **changes: object) -> JobRecord:
        key = (tenant_id, doc_id)
        if key not in self._jobs:
            raise KeyError(doc_id)
        self._jobs[key] = replace(self._jobs[key], **changes)  # type: ignore[arg-type]
        return self._jobs[key]

    def remove(self, tenant_id: str, doc_id: str) -> bool:
        record = self._jobs.pop((tenant_id, doc_id), None)
        if record is None:
            return False
        self._by_hash.pop((tenant_id, record.sha256), None)
        return True

    def list_unfinished(self) -> list[JobRecord]:
        return [record for record in self._jobs.values() if record.status in UNFINISHED]
