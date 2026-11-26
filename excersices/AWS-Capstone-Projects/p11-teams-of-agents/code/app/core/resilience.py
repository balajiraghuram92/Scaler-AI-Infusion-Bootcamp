"""Retry-then-escalate for graph nodes: one try plus MAX_RETRIES retries, then the run routes to escalation.

Wrap only nodes whose side effects are idempotent or come after their last failure point (ADR-002).
Never wrap a node that calls interrupt(): an interrupt is a pause, not a failure.
"""

import time
from collections.abc import Callable
from typing import Any

from langchain_core.runnables import RunnableConfig

from app.core.audit import audit_event
from app.core.context import actor_from

MAX_RETRIES = 2
NodeFn = Callable[[dict[str, Any], RunnableConfig], dict[str, Any]]


def guarded(
    name: str,
    fn: NodeFn,
    key_field: str,
    max_retries: int = MAX_RETRIES,
    backoff_s: float = 0.0,
) -> NodeFn:
    def run(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        actor = actor_from(config)  # outside the try: a missing user_id is a bug, not a retry
        run_key = str(state.get(key_field, ""))
        base = len(state.get("audit", []))
        events: list[dict[str, Any]] = []
        last_error = ""
        for attempt in range(1, max_retries + 2):
            try:
                update = fn(state, config)
            except Exception as exc:  # any node failure is retried, then escalated
                last_error = f"{type(exc).__name__}: {exc}"
                events.append(
                    audit_event(base + len(events) + 1, name, "attempt_failed", run_key, actor,
                                attempt=attempt, error=last_error)
                )
                if backoff_s and attempt <= max_retries:
                    time.sleep(backoff_s * attempt)
                continue
            events.append(audit_event(base + len(events) + 1, name, "node_done", run_key, actor, attempt=attempt))
            return {**update, "audit": events}
        attempts = max_retries + 1
        events.append(
            audit_event(base + len(events) + 1, name, "escalated", run_key, actor,
                        attempts=attempts, last_error=last_error)
        )
        return {
            "status": "escalated",
            "escalation": {"node": name, "attempts": attempts, "last_error": last_error},
            "audit": events,
        }

    return run


def route_unless_escalated(target: str, on_fail: str = "escalate") -> Callable[[dict[str, Any]], str]:
    def route(state: dict[str, Any]) -> str:
        return on_fail if state.get("status") == "escalated" else target

    return route
