"""A batch cancelled mid-run must not stay 'running': the job would show PROCESSING forever."""

import asyncio

import pytest

from app import repository_admin as ra
from app.domain import BATCH_QUEUED


async def test_a_cancelled_batch_goes_back_to_the_queue(container, monkeypatch):
    created = await container.jobs.create("beginner", 3)  # one batch of three lessons
    batch_id = container.job_queue.get()  # the worker takes the message

    async def cancelled(*args, **kwargs):
        raise asyncio.CancelledError()  # what a shutdown or a client cancel looks like inside generate()

    monkeypatch.setattr(container.generator, "generate", cancelled)
    with pytest.raises(asyncio.CancelledError):
        await container.jobs.run_claimed(batch_id)

    assert ra.batch_counts(container.session_factory, created.job_id) == {BATCH_QUEUED: 1}
    assert container.job_queue.depth() == 1  # handed back, so a later worker can finish it
