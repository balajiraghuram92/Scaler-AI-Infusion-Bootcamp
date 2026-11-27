"""HTTP contract for documents: 202 on queue, 200 on duplicate, status, delete, and X-Groups on /ask."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.api import create_app
from app.ingest.blobs import LocalBlobStore
from app.ingest.intake import DocumentIntake
from app.ingest.jobs import JobStore
from app.ingest.queue import JobQueue
from app.ingest.worker import IngestWorker
from app.retrieval.memory_store import InMemoryChunkStore
from tests.fakes import TEST_MODEL, make_service

SALARY = b"# Salary bands\nBand L5 is confidential and covered by the HR policy.\n"
TENANT = {"X-Tenant-Id": "pinecrest"}


@pytest.fixture
def client(tmp_path: Path, store: InMemoryChunkStore, embeddings: DeterministicFakeEmbedding):  # type: ignore[no-untyped-def]
    service, _, _ = make_service(store, embeddings, answer=lambda _prompt: "Band L5 is covered [S1].")
    jobs = JobStore()
    queue = JobQueue(clock=lambda: 0.0)
    intake = DocumentIntake(jobs, queue, LocalBlobStore(tmp_path / "blobs"), store)
    worker = IngestWorker(jobs, queue, store, embeddings, TEST_MODEL)
    return TestClient(create_app(service, intake)), worker


def _upload(client: TestClient, data: bytes, name: str = "salary-bands.md", access: str = "hr"):  # type: ignore[no-untyped-def]
    return client.post(
        "/documents",
        headers=TENANT,
        files={"file": (name, data, "text/markdown")},
        data={"access": access},
    )


def test_upload_returns_202_and_the_job_is_queued(client) -> None:  # type: ignore[no-untyped-def]
    api, _ = client
    response = _upload(api, SALARY)
    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "queued"
    assert body["duplicate"] is False
    assert api.get(f"/documents/{body['doc_id']}", headers=TENANT).json()["status"] == "queued"


def test_the_same_file_again_returns_200_as_a_duplicate(client) -> None:  # type: ignore[no-untyped-def]
    api, _ = client
    first = _upload(api, SALARY).json()
    again = _upload(api, SALARY)
    assert again.status_code == 200
    assert again.json()["duplicate"] is True
    assert again.json()["doc_id"] == first["doc_id"]


def test_a_disallowed_file_type_is_a_400(client) -> None:  # type: ignore[no-untyped-def]
    api, _ = client
    response = _upload(api, b"MZ fake", name="tool.exe")
    assert response.status_code == 400


def test_the_question_respects_the_callers_groups(client) -> None:  # type: ignore[no-untyped-def]
    api, worker = client
    doc_id = _upload(api, SALARY).json()["doc_id"]
    worker.run_next()
    assert api.get(f"/documents/{doc_id}", headers=TENANT).json()["status"] == "indexed"

    question = {"question": "What is the salary band for L5?"}
    public = api.post("/ask", json=question, headers=TENANT).json()
    assert public["grounded"] is False  # the HR page is invisible to a public caller

    hr = api.post("/ask", json=question, headers={**TENANT, "X-Groups": "hr"}).json()
    assert hr["grounded"] is True
    assert hr["citations"][0]["doc_id"] == doc_id


def test_delete_removes_the_chunks_and_the_job(client) -> None:  # type: ignore[no-untyped-def]
    api, worker = client
    doc_id = _upload(api, SALARY).json()["doc_id"]
    worker.run_next()
    removed = api.delete(f"/documents/{doc_id}", headers=TENANT)
    assert removed.status_code == 200
    assert removed.json()["removed_chunks"] >= 1
    assert api.get(f"/documents/{doc_id}", headers=TENANT).status_code == 404


def test_a_bad_status_or_priority_is_a_400(client) -> None:  # type: ignore[no-untyped-def]
    api, _ = client
    bad_status = api.post(
        "/documents", headers=TENANT, files={"file": ("a.md", SALARY, "text/markdown")}, data={"status": "deleted"}
    )
    assert bad_status.status_code == 400
    bad_priority = api.post(
        "/documents", headers=TENANT, files={"file": ("b.md", SALARY, "text/markdown")}, data={"priority": "now"}
    )
    assert bad_priority.status_code == 400


def test_an_invalid_group_header_on_ask_is_a_400(client) -> None:  # type: ignore[no-untyped-def]
    api, _ = client
    response = api.post("/ask", json={"question": "What is the salary band?"}, headers={**TENANT, "X-Groups": "HR!"})
    assert response.status_code == 400
