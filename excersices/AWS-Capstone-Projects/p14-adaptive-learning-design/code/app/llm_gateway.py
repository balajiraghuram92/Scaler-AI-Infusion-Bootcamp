"""LLM gateway: retries, circuit breakers and reroutes in front of the chat models.

The gateway has the same `ainvoke` shape as a chat model, so VariantGenerator can use it unchanged.
On success it copies `failed_attempts` into response_metadata, so the cost cap can charge retries.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage

from app.counters import Counters
from app.model_router import providers_for
from app.resilience import CircuitBreaker, backoff_delays, is_transient

logger = logging.getLogger(__name__)


class AllProvidersDown(RuntimeError):
    """Every provider in the task's chain was open, or failed every attempt (maps to 503 or unavailable)."""


@dataclass
class Provider:
    name: str  # "small", "primary" or "backup", as used by model_router
    llm: Any  # a chat model: it needs ainvoke, and bind_tools when tools are passed
    breaker: CircuitBreaker


class LlmGateway:
    def __init__(
        self,
        providers: dict[str, Provider],
        *,
        attempts: int = 3,
        base_seconds: float = 0.5,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        counters: Counters | None = None,
        call_timeout_s: float = 30.0,
    ) -> None:
        if not providers:
            raise ValueError("LlmGateway needs at least one provider")
        if attempts < 1:
            raise ValueError("attempts must be at least 1")
        if call_timeout_s <= 0:
            raise ValueError("call_timeout_s must be greater than 0")
        self.providers = providers
        self.attempts = attempts
        self.base_seconds = base_seconds
        self.sleep = sleep
        self.counters = counters or Counters()
        self.call_timeout_s = call_timeout_s  # per provider call; a call that never answers counts as a failure

    async def ainvoke(
        self,
        prompt: str | Sequence[BaseMessage],
        task: str = "generation",
        tools: list[dict] | None = None,
    ) -> AIMessage:
        failed = 0
        first_tried: str | None = None
        delays = backoff_delays(self.attempts, self.base_seconds)
        for name in providers_for(task):
            provider = self.providers.get(name)
            if provider is None:  # e.g. no small model configured: skip to the next provider
                continue
            if not provider.breaker.allow():
                self.counters.incr(f"breaker_skip_{name}")
                continue
            first_tried = first_tried or name
            runnable = provider.llm.bind_tools(tools) if tools else provider.llm
            for attempt in range(self.attempts):
                try:
                    msg = await asyncio.wait_for(runnable.ainvoke(prompt), timeout=self.call_timeout_s)
                except asyncio.CancelledError:
                    provider.breaker.release_probe()  # cancelled mid-call: no verdict on the provider, so free the probe
                    raise
                except Exception as exc:
                    if not is_transient(exc):
                        provider.breaker.record_success()  # it answered, so it is healthy; our request is bad
                        raise
                    failed += 1
                    provider.breaker.record_failure()
                    self.counters.incr(f"llm_failures_{name}")
                    logger.warning("transient failure from %s on attempt %d: %s", name, attempt + 1, exc)
                    if attempt == self.attempts - 1 or provider.breaker.state == CircuitBreaker.OPEN:
                        break
                    await self.sleep(delays[attempt])
                    continue
                provider.breaker.record_success()
                if name != first_tried:
                    self.counters.incr("reroutes")
                return msg.model_copy(
                    update={"response_metadata": {**msg.response_metadata, "failed_attempts": failed, "provider": name}}
                )
            self.counters.incr(f"gave_up_{name}")
        raise AllProvidersDown(f"no provider answered task {task!r}; failed calls: {failed}")
