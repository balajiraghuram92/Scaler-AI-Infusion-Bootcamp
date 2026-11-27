"""Broker port. InMemoryBroker runs offline. RabbitMQBroker is a stub until the live phase.

publish() queues a message. wait_for_confirms() blocks until the broker has taken every message
published since the last call (RabbitMQ publisher confirms). The relay marks outbox rows published
only after that call returns.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class BrokerMessage:
    routing_key: str
    message_id: str  # outbox event_id as text; consumers dedupe on it
    body: dict[str, Any]
    headers: dict[str, str] = field(default_factory=dict)  # e.g. {"traceparent": "00-..."}


class Broker(Protocol):
    def publish(
        self,
        *,
        routing_key: str,
        message_id: str,
        body: dict[str, Any],
        headers: dict[str, str] | None = None,
    ) -> None: ...

    def wait_for_confirms(self) -> None: ...


@dataclass
class InMemoryBroker:
    messages: list[BrokerMessage] = field(default_factory=list)
    fail_next: bool = False  # test hook: simulate one outage during publish
    fail_confirm_next: bool = False  # test hook: messages sent, but no confirm comes back

    def publish(
        self,
        *,
        routing_key: str,
        message_id: str,
        body: dict[str, Any],
        headers: dict[str, str] | None = None,
    ) -> None:
        if self.fail_next:
            self.fail_next = False
            raise ConnectionError("simulated broker outage")
        self.messages.append(BrokerMessage(routing_key, message_id, body, dict(headers or {})))

    def wait_for_confirms(self) -> None:
        if self.fail_confirm_next:
            self.fail_confirm_next = False
            raise TimeoutError("simulated missing publisher confirm")


class RabbitMQBroker:
    """Stub. Fails fast when the URL is missing. Publishing is not implemented yet."""

    def __init__(self, url: str | None) -> None:
        if not url:
            raise ValueError("RABBITMQ_URL is not set")
        self._url = url

    def publish(
        self,
        *,
        routing_key: str,
        message_id: str,
        body: dict[str, Any],
        headers: dict[str, str] | None = None,
    ) -> None:
        raise NotImplementedError("live phase: publish with pika to a durable exchange")

    def wait_for_confirms(self) -> None:
        raise NotImplementedError("live phase: channel.confirm_delivery() and waitForConfirms")
