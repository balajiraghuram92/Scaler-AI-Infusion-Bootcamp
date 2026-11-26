"""Read-through cache with TTL, one asyncio.Lock per key (single-flight) and an epoch check.

The epoch stops a load that started before an invalidation from storing a stale value.

Process-local limit: the locks, the epoch and invalidate() live in one process. Other replicas are not
invalidated and do not share the lock, so each can run its own load for the same key. Their pointers
change only when the 300 s TTL expires. Cross-replica invalidation is untested.
See ../docs/DESIGN.md section 12, item 7.
"""

import asyncio
import time
from collections.abc import Awaitable, Callable, Hashable
from typing import Generic, TypeVar

V = TypeVar("V")


class ReadThroughCache(Generic[V]):
    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self._ttl = ttl_seconds
        self._clock = clock
        self._items: dict[Hashable, tuple[float, V]] = {}
        self._locks: dict[Hashable, asyncio.Lock] = {}
        self._epoch: dict[Hashable, int] = {}
        self.hits = 0
        self.misses = 0

    def _get_fresh(self, key: Hashable) -> tuple[V] | None:
        item = self._items.get(key)
        if item is None:
            return None
        expires_at, value = item
        if self._clock() >= expires_at:
            self._items.pop(key, None)
            return None
        return (value,)  # tuple wrapper so a cached None is still a hit

    async def get_or_load(self, key: Hashable, loader: Callable[[], Awaitable[V]]) -> V:
        fresh = self._get_fresh(key)
        if fresh is not None:
            self.hits += 1
            return fresh[0]
        lock = self._locks.get(key)
        if lock is None:
            lock = self._locks[key] = asyncio.Lock()
        async with lock:
            fresh = self._get_fresh(key)  # another waiter may have loaded it while we waited
            if fresh is not None:
                self.hits += 1
                return fresh[0]
            self.misses += 1
            epoch = self._epoch.get(key, 0)
            value = await loader()  # if this raises, nothing is cached
            if self._epoch.get(key, 0) == epoch:  # no invalidation happened while loading
                self._items[key] = (self._clock() + self._ttl, value)
            return value

    def invalidate(self, key: Hashable) -> None:
        self._epoch[key] = self._epoch.get(key, 0) + 1
        self._items.pop(key, None)

    def hit_ratio(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total else 0.0
