"""Limits and tracing: token bucket, circuit breaker, a call budget that stops the model inside the claims graph, and cost maths."""

import json
from decimal import Decimal

import pytest

from app.claims.graph import build_claims_graph
from app.claims.store import HumanQueue, Ledger
from app.core.limits import CircuitBreaker, CircuitOpen, TokenBucket
from app.core.trace import CallTrace, dump_events, estimate_cost
from helpers import RecordingFakeChat, script_c1001


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def boom():
    raise TimeoutError("provider down")


def test_token_bucket_allows_a_burst_then_refills_over_time():
    clock = Clock()
    bucket = TokenBucket(rate_per_s=1.0, capacity=2.0, clock=clock)
    assert [bucket.allow(), bucket.allow(), bucket.allow()] == [True, True, False]
    clock.now = 1.0
    assert bucket.allow() is True
    assert bucket.allow() is False


def test_circuit_opens_after_three_failures_and_allows_a_trial_after_cooldown():
    clock = Clock()
    breaker = CircuitBreaker(failure_threshold=3, cooldown_s=30.0, clock=clock)
    for _ in range(3):
        with pytest.raises(TimeoutError):
            breaker.call(boom)
    with pytest.raises(CircuitOpen):
        breaker.call(lambda: "never called")
    clock.now = 31.0
    assert breaker.call(lambda: "ok") == "ok"
    assert breaker.opened_at is None


def test_a_failed_trial_call_reopens_the_circuit_at_once():
    clock = Clock()
    breaker = CircuitBreaker(failure_threshold=1, cooldown_s=10.0, clock=clock)
    with pytest.raises(TimeoutError):
        breaker.call(boom)
    clock.now = 11.0
    with pytest.raises(TimeoutError):
        breaker.call(boom)
    clock.now = 15.0
    with pytest.raises(CircuitOpen):
        breaker.call(lambda: "x")


def test_cost_is_exact_decimal_arithmetic_per_million_tokens():
    assert estimate_cost(1000, 500, Decimal("100"), Decimal("400")) == Decimal("0.3000")


def test_a_call_budget_stops_the_model_and_escalates_the_claim(policy, claims, tmp_path):
    llm = RecordingFakeChat(responses=script_c1001())
    trace = CallTrace(correlation_id="cid-test-1", max_calls=2)
    graph = build_claims_graph(llm, policy, Ledger(tmp_path / "ledger"), HumanQueue(tmp_path / "queue"))
    claim = claims["C-1001"]
    config = {"configurable": {"thread_id": claim["claim_id"], "user_id": "adjuster-07"}, "callbacks": [trace]}
    graph.invoke({"claim_id": claim["claim_id"], "claim": claim, "audit": []}, config)
    final = graph.get_state(config).values
    assert final["status"] == "escalated"
    assert final["escalation"]["node"] == "match_policy"
    assert "budget" in final["escalation"]["last_error"]
    assert len(llm.seen) == 2  # the third call never reached the model
    assert trace.calls == 2
    assert all(json.loads(line)["cid"] == "cid-test-1" for line in dump_events(trace.events).splitlines())
