"""Broker port. InMemoryBroker runs offline. RabbitMQBroker is a stub until Phase 5."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class BrokerMessage:
    routing_key: str
    message_id: str  # outbox event_id as text; consumers dedupe on it
    body: dict[str, Any]


class Broker(Protocol):
    def publish(self, *, routing_key: str, message_id: str, body: dict[str, Any]) -> None: ...


@dataclass
class InMemoryBroker:
    messages: list[BrokerMessage] = field(default_factory=list)
    fail_next: bool = False  # test hook: simulate one outage

    def publish(self, *, routing_key: str, message_id: str, body: dict[str, Any]) -> None:
        if self.fail_next:
            self.fail_next = False
            raise ConnectionError("simulated broker outage")
        self.messages.append(BrokerMessage(routing_key, message_id, body))


class RabbitMQBroker:
    """Stub. Fails fast when the URL is missing. Publishing is not implemented yet."""

    def __init__(self, url: str | None) -> None:
        if not url:
            raise ValueError("RABBITMQ_URL is not set")
        self._url = url

    def publish(self, *, routing_key: str, message_id: str, body: dict[str, Any]) -> None:
        raise NotImplementedError("Phase 5: publish with pika to a durable exchange, with publisher confirms")
