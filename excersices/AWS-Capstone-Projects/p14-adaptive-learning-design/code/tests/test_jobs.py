"""Phase 7: async generation jobs. 202 at submit, batches on the queue, duplicate delivery is harmless,
a poison batch is retried then marked dead, and the job status is derived from the batch rows."""

import asyncio

import pytest

from app.domain import NothingToGenerate
from app.jobs import job_status
from tests.fakes import CountingFakeLLM, lesson_json
from tests.helpers import BODY, REVIEWER_HEADERS


async def test_sync_route_generates_small_batches_immediately(client, container):
    response = await client.post(
        "/admin/generation", headers=REVIEWER_HEADERS, json={"level": "beginner", "count": 2}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["count_generated"] == 2 and body["status"] == "pending_review"


async def test_sync_route_refuses_big_batches(client):
    response = await client.post(
        "/admin/generation", headers=REVIEWER_HEADERS, json={"level": "beginner", "count": 6}
    )
    assert response.status_code == 422


async def test_async_job_returns_202_then_completes_after_the_worker_drains(client, container):
    response = await client.post(
        "/admin/generation-jobs", headers=REVIEWER_HEADERS, json={"level": "beginner", "count": 3}
    )
    assert response.status_code == 202
    job = response.json()
    assert job["status"] == "PENDING" and job["results_url"] is None
    assert job["accepted"] == 3

    await container.jobs.drain()
    status = (await client.get(job["status_url"], headers=REVIEWER_HEADERS)).json()
    assert status["status"] == "COMPLETED"
    assert status["results_url"] == f"/admin/generation-jobs/{job['job_id']}/variants"
    variants = (await client.get(status["results_url"], headers=REVIEWER_HEADERS)).json()
    assert len(variants) == 3 and all(v["status"] == "pending_review" for v in variants)


async def test_duplicate_delivery_of_a_batch_does_nothing(container):
    created = await container.jobs.create("beginner", 3)
    batch_id = container.job_queue.get()
    container.job_queue.put(batch_id)  # the original message is back on the queue...
    container.job_queue.put(batch_id)  # ...and the same message is delivered a second time
    await container.jobs.drain()
    status = await container.jobs.status(created.job_id)
    assert status.status == "COMPLETED"
    assert container.telemetry.counters.get("batches_skipped") == 1
    assert container.telemetry.counters.get("batches_done") == 1


async def test_a_retried_batch_does_not_write_a_second_variant(container):
    created = await container.jobs.create("beginner", 1)
    await container.jobs.drain()
    # simulate a crash-and-retry: put the done batch back to queued and run it again
    from app.models_jobs import GenerationBatch
    from app.domain import BATCH_QUEUED
    from sqlalchemy import update

    with container.session_factory() as s, s.begin():
        s.execute(update(GenerationBatch).values(status=BATCH_QUEUED))
    container.job_queue.put(1)
    await container.jobs.drain()
    assert (await container.jobs.status(created.job_id)).status == "COMPLETED"
    from app.models import LessonVariant
    from sqlalchemy import func, select

    with container.session_factory() as s:
        assert s.scalar(select(func.count()).select_from(LessonVariant)) == 1


async def test_poison_batch_is_retried_then_marked_dead_and_the_job_is_partial(container, monkeypatch):
    container.jobs.batch_size = 1  # one batch per lesson, so one poisoned lesson leaves the others done
    created = await container.jobs.create("beginner", 3)
    original = container.generator.generate

    async def poisoned(lesson_id, level, job_id=None):
        if lesson_id == "L-002":
            raise RuntimeError("bad input for this lesson")
        return await original(lesson_id, level, job_id=job_id)

    monkeypatch.setattr(container.generator, "generate", poisoned)
    await container.jobs.drain()
    view = await container.jobs.status(created.job_id)
    assert view.status == "PARTIAL"  # one batch of three lessons is dead
    assert container.telemetry.counters.get("batches_requeued") == 2
    assert container.telemetry.counters.get("batches_dead") == 1


def test_job_status_is_derived_from_batch_counts():
    assert job_status({}) == "PENDING"
    assert job_status({"queued": 2}) == "PENDING"
    assert job_status({"queued": 1, "running": 1}) == "PROCESSING"
    assert job_status({"done": 2}) == "COMPLETED"
    assert job_status({"done": 1, "dead": 1}) == "PARTIAL"
    assert job_status({"dead": 2}) == "FAILED"


async def test_nothing_left_to_generate_is_refused(container):
    await container.jobs.create("beginner", 3)
    await container.jobs.drain()
    with pytest.raises(NothingToGenerate):
        await container.jobs.create("beginner", 3)
