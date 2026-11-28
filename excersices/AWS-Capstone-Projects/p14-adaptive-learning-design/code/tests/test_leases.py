"""Phase 7 extension: a worker that dies mid-batch leaves a lease behind. The sweeper requeues the batch
when the lease expires, so the job finishes. Every test drives time with a fake clock, never a sleep."""

from app import repository_admin as ra
from app.domain import BATCH_DEAD, BATCH_RUNNING, MAX_BATCH_ATTEMPTS
from app.job_status import job_status
from app.leases import claim_batch, reap_expired

LEASE = 600.0


class FakeClock:
    def __init__(self, now: float = 1_000.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def _use_fake_clock(container) -> FakeClock:
    clock = FakeClock()
    container.jobs.clock = clock
    container.jobs.lease_seconds = LEASE
    return clock


async def test_crashed_workers_batch_returns_to_the_queue_after_the_lease(container):
    clock = _use_fake_clock(container)
    created = await container.jobs.create("beginner", 3)
    batch_id = container.job_queue.get()
    assert claim_batch(container.session_factory, batch_id, clock(), LEASE) is not None  # then the worker dies

    clock.advance(LEASE - 1)  # one second before the lease ends: the batch is still someone's
    await container.jobs.drain()
    assert ra.batch_counts(container.session_factory, created.job_id) == {BATCH_RUNNING: 1}
    assert container.job_queue.depth() == 0

    clock.advance(1)  # the lease ends exactly now: the sweeper hands the batch to a live worker
    await container.jobs.drain()
    assert (await container.jobs.status(created.job_id)).status == "COMPLETED"
    assert container.telemetry.counters.get("leases_expired") == 1


async def test_a_live_lease_is_never_reclaimed(container):
    clock = _use_fake_clock(container)
    await container.jobs.create("beginner", 3)
    batch_id = container.job_queue.get()
    claim_batch(container.session_factory, batch_id, clock(), LEASE)
    clock.advance(LEASE / 2)
    assert reap_expired(container.session_factory, container.job_queue, container.telemetry.counters, clock()) == 0
    assert container.job_queue.depth() == 0


async def test_a_batch_that_keeps_dying_is_marked_dead_after_max_attempts(container):
    clock = _use_fake_clock(container)
    created = await container.jobs.create("beginner", 3)
    counters = container.telemetry.counters
    for attempt in range(1, MAX_BATCH_ATTEMPTS + 1):
        batch_id = container.job_queue.get()  # the sweeper put it back on the queue (attempt 1: created it)
        claim = claim_batch(container.session_factory, batch_id, clock(), LEASE)
        assert claim is not None and claim.attempts == attempt
        clock.advance(LEASE)  # the worker dies again; only the sweeper runs, never a drain
        reap_expired(container.session_factory, container.job_queue, counters, clock())
    assert ra.batch_counts(container.session_factory, created.job_id) == {BATCH_DEAD: 1}
    assert job_status({BATCH_DEAD: 1}) == "FAILED"
    assert container.job_queue.depth() == 0
    assert counters.get("leases_expired") == MAX_BATCH_ATTEMPTS


async def test_a_finished_batch_is_never_swept_even_long_after_its_lease(container):
    clock = _use_fake_clock(container)
    created = await container.jobs.create("beginner", 3)
    await container.jobs.drain()
    clock.advance(10 * LEASE)
    await container.jobs.drain()
    assert (await container.jobs.status(created.job_id)).status == "COMPLETED"
    assert "leases_expired" not in container.telemetry.counters.snapshot()
