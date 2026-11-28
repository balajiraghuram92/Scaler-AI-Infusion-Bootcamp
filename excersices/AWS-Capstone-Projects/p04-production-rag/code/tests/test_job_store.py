"""Job storage contract. The same tests run on the in-memory fake (JobStore) and on PgJobStore over SQLite.

SQLite stands in for PostgreSQL here: the ORM types are the same, but the SQL file itself runs only on
PostgreSQL (untested offline; see code/README.md). The restart test uses a file database, so a second
engine (a "new process") sees the jobs the first one wrote.
"""

from pathlib import Path

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.ingest.blobs import LocalBlobStore
from app.ingest.intake import DocumentIntake
from app.ingest.jobs import JobRecord, JobStatus, JobStore
from app.ingest.pg_jobs import MIGRATION, JobBase, JobRow, PgJobStore
from app.ingest.queue import JobQueue
from app.ingest.worker import IngestWorker, requeue_unfinished
from app.retrieval.memory_store import InMemoryChunkStore
from tests.fakes import TEST_MODEL

PUBLIC = ("public",)
MARKDOWN = b"# Returns\nItems can be returned within 30 days.\n"


def _record(doc_id: str = "returns-aaaa", tenant: str = "pinecrest", sha: str = "a" * 64,
            status: JobStatus = JobStatus.QUEUED, priority: str = "interactive") -> JobRecord:
    return JobRecord(tenant_id=tenant, doc_id=doc_id, filename="returns.md", sha256=sha,
                     blob_path="/blobs/x", access=PUBLIC, doc_status="active", priority=priority, status=status)


def _sqlite_store() -> PgJobStore:
    engine = create_engine("sqlite://", poolclass=StaticPool)
    JobBase.metadata.create_all(engine)
    return PgJobStore(sessionmaker(engine))


@pytest.fixture(params=["memory", "durable"])
def repo(request):  # type: ignore[no-untyped-def]
    return JobStore() if request.param == "memory" else _sqlite_store()


def test_create_then_get_returns_the_same_record(repo) -> None:  # type: ignore[no-untyped-def]
    created = repo.create(_record())
    assert repo.get("pinecrest", "returns-aaaa") == created


def test_a_second_job_with_the_same_doc_id_is_refused(repo) -> None:  # type: ignore[no-untyped-def]
    repo.create(_record())
    with pytest.raises(ValueError):
        repo.create(_record(sha="b" * 64))


def test_lookups_are_scoped_to_the_tenant(repo) -> None:  # type: ignore[no-untyped-def]
    repo.create(_record())
    assert repo.get("other-tenant", "returns-aaaa") is None
    assert repo.find_by_hash("other-tenant", "a" * 64) is None
    assert repo.find_by_hash("pinecrest", "a" * 64) is not None


def test_update_changes_status_and_attempts(repo) -> None:  # type: ignore[no-untyped-def]
    repo.create(_record())
    updated = repo.update("pinecrest", "returns-aaaa", status=JobStatus.PROCESSING, attempts=2)
    assert updated.status is JobStatus.PROCESSING and updated.attempts == 2
    assert repo.get("pinecrest", "returns-aaaa").attempts == 2  # type: ignore[union-attr]


def test_update_of_a_missing_job_raises_key_error(repo) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(KeyError):
        repo.update("pinecrest", "nope", status=JobStatus.FAILED)


def test_remove_returns_true_once_and_frees_the_hash(repo) -> None:  # type: ignore[no-untyped-def]
    repo.create(_record())
    assert repo.remove("pinecrest", "returns-aaaa") is True
    assert repo.remove("pinecrest", "returns-aaaa") is False
    assert repo.find_by_hash("pinecrest", "a" * 64) is None


def test_list_unfinished_returns_queued_and_processing_only(repo) -> None:  # type: ignore[no-untyped-def]
    repo.create(_record("q-aaaa", sha="1" * 64, status=JobStatus.QUEUED))
    repo.create(_record("p-aaaa", sha="2" * 64, status=JobStatus.PROCESSING))
    repo.create(_record("i-aaaa", sha="3" * 64, status=JobStatus.INDEXED))
    repo.create(_record("f-aaaa", sha="4" * 64, status=JobStatus.FAILED))
    assert sorted(job.doc_id for job in repo.list_unfinished()) == ["p-aaaa", "q-aaaa"]


def test_sql_migration_has_the_same_columns_as_the_orm() -> None:
    sql = MIGRATION.read_text(encoding="utf-8")
    assert "PRIMARY KEY (tenant_id, doc_id)" in sql and "UNIQUE (tenant_id, sha256)" in sql
    body = sql[sql.index("CREATE TABLE IF NOT EXISTS ingest_jobs (") :]
    body = body[body.index("(") + 1 : body.index("\n);")]
    names = set()
    for line in body.splitlines():
        words = line.strip().split()
        if words and words[0].isidentifier() and words[0] not in ("PRIMARY", "UNIQUE"):
            names.add(words[0])
    assert names == set(JobRow.__table__.columns.keys())


def test_restart_requeues_unfinished_jobs_and_indexes_them(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'jobs.db'}"
    store = InMemoryChunkStore(dim=32)
    embeddings = DeterministicFakeEmbedding(size=32)
    blobs = LocalBlobStore(tmp_path / "blobs")

    first = create_engine(url)
    JobBase.metadata.create_all(first)
    jobs_before = PgJobStore(sessionmaker(first))
    clock_before = JobQueue(clock=lambda: 0.0)
    job, _ = DocumentIntake(jobs_before, clock_before, blobs, store).submit("pinecrest", "returns.md", MARKDOWN, frozenset(PUBLIC))
    # The process dies here: the in-memory queue is lost, the job row is not.

    jobs_after = PgJobStore(sessionmaker(create_engine(url)))
    queue_after = JobQueue(clock=lambda: 0.0)
    assert requeue_unfinished(jobs_after, queue_after) == 1
    assert IngestWorker(jobs_after, queue_after, store, embeddings, TEST_MODEL).run_next() is True
    done = jobs_after.get("pinecrest", job.doc_id)
    assert done is not None and done.status is JobStatus.INDEXED and done.chunks >= 1
    assert requeue_unfinished(jobs_after, JobQueue(clock=lambda: 0.0)) == 0  # indexed jobs are not requeued
