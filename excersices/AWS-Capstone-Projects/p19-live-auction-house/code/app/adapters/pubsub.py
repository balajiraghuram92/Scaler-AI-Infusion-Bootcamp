"""Pub/sub port for live bid updates. InMemoryPubSub runs offline. RedisPubSub is a stub until Phase 5."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from typing import Any, Protocol

Handler = Callable[[dict[str, Any]], None]


class PubSub(Protocol):
    def publish(self, *, channel: str, body: dict[str, Any]) -> None: ...


class InMemoryPubSub:
    def __init__(self) -> None:
        self.published: list[tuple[str, dict[str, Any]]] = []
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, channel: str, handler: Handler) -> None:
        self._subscribers[channel].append(handler)

    def publish(self, *, channel: str, body: dict[str, Any]) -> None:
        self.published.append((channel, body))
        for handler in list(self._subscribers.get(channel, [])):
            handler(body)


class RedisPubSub:
    """Stub. Fails fast when the URL is missing. Publishing is not implemented yet."""

    def __init__(self, url: str | None) -> None:
        if not url:
            raise ValueError("REDIS_URL is not set")
        self._url = url

    def publish(self, *, channel: str, body: dict[str, Any]) -> None:
        raise NotImplementedError("Phase 5: PUBLISH with redis-py; Socket.IO subscribes on the app side")
