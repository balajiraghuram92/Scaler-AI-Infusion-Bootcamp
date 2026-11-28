"""Per-call timeout, and a half-open probe that is cancelled must release the provider.
Every await here is bounded, so a regression fails the test instead of hanging the run."""

import asyncio

import pytest

from app.counters import Counters
from app.llm_gateway import AllProvidersDown, LlmGateway, Provider
from app.resilience import CircuitBreaker


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class HangingLLM:
    """Never answers. Holds a call open until it is cancelled or times out."""

    def bind_tools(self, tools):  # the gateway calls this only when tools are passed
        return self

    async def ainvoke(self, prompt, **kwargs):
        await asyncio.Event().wait()


async def test_a_call_that_never_answers_times_out_and_counts_as_a_failure():
    counters = Counters()
    gateway = LlmGateway(
        {"primary": Provider("primary", HangingLLM(), CircuitBreaker(min_calls=1))},
        attempts=1, base_seconds=0.0, counters=counters, call_timeout_s=0.05,
    )
    with pytest.raises(AllProvidersDown):
        await asyncio.wait_for(gateway.ainvoke("hi"), timeout=2)  # the outer bound fails the test if it hangs
    assert counters.get("llm_failures_primary") == 1


async def test_a_cancelled_probe_frees_the_half_open_slot():
    clock = FakeClock()
    breaker = CircuitBreaker(min_calls=1, cooldown_seconds=30, clock=clock)
    breaker.record_failure()  # one failure at min_calls=1 opens the breaker
    clock.now = 30.0  # cooldown over: half-open
    gateway = LlmGateway({"primary": Provider("primary", HangingLLM(), breaker)}, attempts=1, call_timeout_s=60)

    probe = asyncio.create_task(gateway.ainvoke("hi"))  # takes the one probe slot
    await asyncio.sleep(0)
    assert breaker.allow() is False  # the probe holds the slot

    probe.cancel()  # for example a client disconnect or shutdown
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(probe, timeout=2)
    assert breaker.allow() is True  # released: the next caller may probe
