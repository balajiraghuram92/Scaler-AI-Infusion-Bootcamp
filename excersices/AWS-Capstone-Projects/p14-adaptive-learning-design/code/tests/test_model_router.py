"""Phase 8: the router's rules, and the gateway's retries, reroutes and breaker skips (all offline)."""

import pytest
from langchain_core.messages import AIMessage

from app.counters import Counters
from app.llm_gateway import AllProvidersDown, LlmGateway, Provider
from app.model_router import providers_for, tier_for
from app.resilience import CircuitBreaker
from tests.fakes import FailingLLM, ScriptedToolLLM, script


async def _no_sleep(_seconds: float) -> None:
    return None


def test_router_rules_by_task():
    assert tier_for("feedback") == "simple" and providers_for("feedback")[0] == "small"
    assert providers_for("generation") == ("primary", "backup")
    assert tier_for("premium_explanation") == "premium"
    with pytest.raises(ValueError):
        tier_for("unknown-task")


def _gateway(primary, backup=None, attempts=3, min_calls=5):
    providers = {"primary": Provider("primary", primary, CircuitBreaker(min_calls=min_calls, cooldown_seconds=30))}
    if backup is not None:
        providers["backup"] = Provider("backup", backup, CircuitBreaker(min_calls=min_calls, cooldown_seconds=30))
    counters = Counters()
    gateway = LlmGateway(providers, attempts=attempts, base_seconds=0.0, sleep=_no_sleep, counters=counters)
    return gateway, counters


async def test_success_returns_the_message_with_zero_failed_attempts():
    llm = ScriptedToolLLM(messages=script("hello there"))
    gateway, _ = _gateway(llm)
    msg = await gateway.ainvoke("hi", task="generation")
    assert msg.response_metadata["failed_attempts"] == 0
    assert msg.response_metadata["provider"] == "primary"


async def test_transient_failures_are_retried_then_succeed_on_the_same_provider():
    class FlakyThenOk(ScriptedToolLLM):
        failures_left: int = 2

        def _generate(self, *args, **kwargs):  # type: ignore[override]
            if self.failures_left:
                self.failures_left -= 1
                raise TimeoutError("slow provider")
            return super()._generate(*args, **kwargs)

    llm = FlakyThenOk(messages=script("recovered"))
    gateway, counters = _gateway(llm, attempts=3)
    msg = await gateway.ainvoke("hi")
    assert msg.response_metadata["failed_attempts"] == 2
    assert counters.get("llm_failures_primary") == 2


async def test_all_attempts_failing_reroutes_to_the_backup():
    primary = FailingLLM(responses=["x"], error=TimeoutError("down"))
    backup = ScriptedToolLLM(messages=script("from the backup"))
    gateway, counters = _gateway(primary, backup, attempts=3)
    msg = await gateway.ainvoke("hi", task="generation")
    assert msg.response_metadata["provider"] == "backup"
    assert primary.calls == 3
    assert msg.response_metadata["failed_attempts"] == 3  # the cap will charge these three calls
    assert counters.get("reroutes") == 1 and counters.get("gave_up_primary") == 1


async def test_non_transient_error_is_raised_and_not_rerouted():
    primary = FailingLLM(responses=["x"], error=ValueError("bad request"))
    backup = ScriptedToolLLM(messages=script("never used"))
    gateway, _ = _gateway(primary, backup)
    with pytest.raises(ValueError):
        await gateway.ainvoke("hi")
    assert primary.calls == 1  # a bad request is not a provider outage: no retry, no reroute


async def test_open_breaker_skips_the_provider_without_calling_it():
    primary = FailingLLM(responses=["x"], error=TimeoutError("down"))
    backup = ScriptedToolLLM(messages=script("from the backup", "still the backup"))
    gateway, counters = _gateway(primary, backup, attempts=1, min_calls=1)  # one failure is a 100% rate
    await gateway.ainvoke("first")  # primary fails once, the breaker opens, backup answers
    calls_before = primary.calls
    await gateway.ainvoke("second")
    assert primary.calls == calls_before  # skipped while open
    assert counters.get("breaker_skip_primary") == 1


async def test_every_provider_down_raises_all_providers_down():
    primary = FailingLLM(responses=["x"], error=TimeoutError("down"))
    backup = FailingLLM(responses=["x"], error=ConnectionError("down"))
    gateway, _ = _gateway(primary, backup, attempts=2)
    with pytest.raises(AllProvidersDown):
        await gateway.ainvoke("hi")


def test_gateway_needs_a_provider_and_positive_attempts():
    with pytest.raises(ValueError):
        LlmGateway({})
    with pytest.raises(ValueError):
        LlmGateway({"primary": Provider("primary", ScriptedToolLLM(messages=script("x")), CircuitBreaker())}, attempts=0)
