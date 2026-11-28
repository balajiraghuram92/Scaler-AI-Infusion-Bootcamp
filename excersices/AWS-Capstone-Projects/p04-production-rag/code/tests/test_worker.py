"""Ingest jobs: statuses, retry back-off (10, 30, 60 s), dead-letter after four attempts, de-duplication,
interactive-before-bulk ordering, and deletion of a queued document. The clock is fake, so nothing sleeps."""

import hashlib
from pathlib import Path

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.ingest.blobs import LocalBlobStore
from app.ingest.errors import PermanentIngestError
from app.ingest.intake import DocumentIntake
from app.ingest.jobs import JobStatus, JobStore
from app.ingest.queue import JobQueue
from app.ingest.worker import IngestWorker
from app.retrieval.memory_store import InMemoryChunkStore
from tests.fakes import TEST_MODEL

MARKDOWN = b"# Returns\nItems can be returned within 30 days.\n"
PUBLIC = frozenset({"public"})


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def _boom(path: Path, tenant_id: str):  # type: ignore[no-untyped-def]
    raise RuntimeError("OCR service timed out")


@pytest.fixture
def parts(tmp_path: Path, store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding):  # type: ignore[no-untyped-def]
    clock = FakeClock()
    jobs = JobStore()
    queue = JobQueue(clock=clock)
    intake = DocumentIntake(jobs, queue, LocalBlobStore(tmp_path / "blobs"), store)
    return clock, jobs, queue, intake, store, embeddings


def test_upload_is_queued_then_indexed(parts) -> None:  # type: ignore[no-untyped-def]
    clock, jobs, queue, intake, store, embeddings = parts
    job, duplicate = intake.submit("pinecrest", "returns.md", MARKDOWN, PUBLIC)
    assert duplicate is False
    assert job.status is JobStatus.QUEUED
    assert queue.depth() == 1
    worker = IngestWorker(jobs, queue, store, embeddings, TEST_MODEL)
    assert worker.run_next() is True
    done = intake.status("pinecrest", job.doc_id)
    assert done is not None and done.status is JobStatus.INDEXED
    assert done.chunks >= 1
    assert len(store.list_chunks("pinecrest", PUBLIC)) == done.chunks


def test_the_same_bytes_are_a_duplicate_of_the_first_job(parts) -> None:  # type: ignore[no-untyped-def]
    _, _, _, intake, _, _ = parts
    first, _ = intake.submit("pinecrest", "returns.md", MARKDOWN, PUBLIC)
    second, duplicate = intake.submit("pinecrest", "returns-copy.md", MARKDOWN, PUBLIC)
    assert duplicate is True
    assert second.doc_id == first.doc_id


def test_the_same_bytes_in_another_tenant_are_not_a_duplicate(parts) -> None:  # type: ignore[no-untyped-def]
    _, _, _, intake, _, _ = parts
    first, _ = intake.submit("pinecrest", "returns.md", MARKDOWN, PUBLIC)
    other, duplicate = intake.submit("rival", "returns.md", MARKDOWN, PUBLIC)
    assert duplicate is False
    assert other.tenant_id == "rival"
    assert other.doc_id == first.doc_id  # same name and bytes, but a separate tenant's job


def test_failures_back_off_then_dead_letter_after_four_attempts(parts) -> None:  # type: ignore[no-untyped-def]
    clock, jobs, queue, intake, store, embeddings = parts
    job, _ = intake.submit("pinecrest", "returns.md", MARKDOWN, PUBLIC)
    worker = IngestWorker(jobs, queue, store, embeddings, TEST_MODEL, loader=_boom)

    assert worker.run_next() is True  # attempt 1 fails, retry due at t=10
    assert intake.status("pinecrest", job.doc_id).attempts == 1
    assert worker.run_next() is False  # nothing ready yet
    clock.now = 10.0
    assert worker.run_next() is True  # attempt 2 fails, retry due at t=40
    clock.now = 39.0
    assert worker.run_next() is False
    clock.now = 40.0
    assert worker.run_next() is True  # attempt 3 fails, retry due at t=100
    clock.now = 100.0
    assert worker.run_next() is True  # attempt 4 fails: dead-letter

    final = intake.status("pinecrest", job.doc_id)
    assert final.status is JobStatus.FAILED
    assert final.attempts == 4
    assert "OCR service timed out" in final.error
    assert queue.depth() == 0


def test_a_retry_that_succeeds_ends_indexed(parts) -> None:  # type: ignore[no-untyped-def]
    clock, jobs, queue, intake, store, embeddings = parts
    job, _ = intake.submit("pinecrest", "returns.md", MARKDOWN, PUBLIC)
    calls = {"n": 0}
    from app.ingest.loader import load_document

    def flaky(path: Path, tenant_id: str):  # type: ignore[no-untyped-def]
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("temporary")
        return load_document(path, tenant_id)

    worker = IngestWorker(jobs, queue, store, embeddings, TEST_MODEL, loader=flaky)
    worker.run_next()
    clock.now = 10.0
    worker.run_next()
    done = intake.status("pinecrest", job.doc_id)
    assert done.status is JobStatus.INDEXED
    assert done.attempts == 2
    assert done.error == ""


def test_interactive_jobs_run_before_bulk_jobs(parts) -> None:  # type: ignore[no-untyped-def]
    _, _, queue, _, _, _ = parts
    queue.push(("pinecrest", "archive-scan"), priority="bulk")
    queue.push(("pinecrest", "chat-upload"), priority="interactive")
    assert queue.pop() == ("pinecrest", "chat-upload")
    assert queue.pop() == ("pinecrest", "archive-scan")


def test_an_unknown_priority_is_rejected_before_a_job_is_created(parts) -> None:  # type: ignore[no-untyped-def]
    _, jobs, _, intake, _, _ = parts
    with pytest.raises(ValueError):
        intake.submit("pinecrest", "returns.md", MARKDOWN, PUBLIC, priority="urgent")
    assert jobs.find_by_hash("pinecrest", hashlib.sha256(MARKDOWN).hexdigest()) is None


def test_deleting_a_queued_document_skips_it(parts) -> None:  # type: ignore[no-untyped-def]
    _, jobs, queue, intake, store, embeddings = parts
    job, _ = intake.submit("pinecrest", "returns.md", MARKDOWN, PUBLIC)
    assert intake.delete("pinecrest", job.doc_id) == 0
    worker = IngestWorker(jobs, queue, store, embeddings, TEST_MODEL)
    assert worker.run_next() is True  # the queued key is popped and ignored
    assert store.list_chunks("pinecrest", PUBLIC) == []
    assert intake.status("pinecrest", job.doc_id) is None


def test_two_uploads_with_one_file_name_get_their_own_urls(parts) -> None:  # type: ignore[no-untyped-def]
    # The URL is built from the document id. Built from the file name, both pages would share one URL.
    _, jobs, queue, intake, store, embeddings = parts
    first, _ = intake.submit("pinecrest", "returns.md", MARKDOWN, PUBLIC)
    second, _ = intake.submit("pinecrest", "returns.md", b"# Returns\nCard refunds take 5 to 7 days.\n", PUBLIC)
    worker = IngestWorker(jobs, queue, store, embeddings, TEST_MODEL)
    worker.run_next()
    worker.run_next()
    urls = {chunk.doc_id: chunk.url for chunk in store.list_chunks("pinecrest", PUBLIC)}
    assert first.doc_id != second.doc_id
    assert urls == {
        first.doc_id: f"https://pinecrest.example/help/{first.doc_id}",
        second.doc_id: f"https://pinecrest.example/help/{second.doc_id}",
    }


def _corrupt(path: Path, tenant_id: str):  # type: ignore[no-untyped-def]
    raise PermanentIngestError("returns.md is not a readable PDF")


def test_a_corrupt_file_is_retried_by_default_like_the_site(parts) -> None:  # type: ignore[no-untyped-def]
    _, jobs, queue, intake, store, embeddings = parts
    job, _ = intake.submit("pinecrest", "returns.md", MARKDOWN, PUBLIC)
    worker = IngestWorker(jobs, queue, store, embeddings, TEST_MODEL, loader=_corrupt)
    worker.run_next()
    after = intake.status("pinecrest", job.doc_id)
    assert after.status is JobStatus.QUEUED  # retry scheduled, not dead-lettered
    assert queue.depth() == 1


def test_a_corrupt_file_is_dead_lettered_at_once_when_fail_fast_is_on(parts) -> None:  # type: ignore[no-untyped-def]
    _, jobs, queue, intake, store, embeddings = parts
    job, _ = intake.submit("pinecrest", "returns.md", MARKDOWN, PUBLIC)
    worker = IngestWorker(jobs, queue, store, embeddings, TEST_MODEL, loader=_corrupt, fail_fast_permanent=True)
    worker.run_next()
    after = intake.status("pinecrest", job.doc_id)
    assert after.status is JobStatus.FAILED
    assert after.attempts == 1
    assert queue.depth() == 0


def test_a_transient_error_is_retried_even_when_fail_fast_is_on(parts) -> None:  # type: ignore[no-untyped-def]
    _, jobs, queue, intake, store, embeddings = parts
    job, _ = intake.submit("pinecrest", "returns.md", MARKDOWN, PUBLIC)
    worker = IngestWorker(jobs, queue, store, embeddings, TEST_MODEL, loader=_boom, fail_fast_permanent=True)
    worker.run_next()
    assert intake.status("pinecrest", job.doc_id).status is JobStatus.QUEUED
