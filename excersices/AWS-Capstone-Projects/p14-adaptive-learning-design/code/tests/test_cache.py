"""Read-through cache: hit and miss, TTL, failed loads, stampede, and invalidation during a load."""

import asyncio

import pytest

from app.cache import ReadThroughCache


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


async def test_hit_and_miss_are_counted():
    cache: ReadThroughCache[str] = ReadThroughCache(ttl_seconds=60)
    loads = 0

    async def loader() -> str:
        nonlocal loads
        loads += 1
        return "body"

    key = ("L-001", "beginner", 1)
    assert await cache.get_or_load(key, loader) == "body"  # miss
    assert await cache.get_or_load(key, loader) == "body"  # hit
    assert loads == 1
    assert (cache.hits, cache.misses) == (1, 1)
    assert cache.hit_ratio() == 0.5


async def test_ttl_expiry_forces_a_reload():
    clock = FakeClock()
    cache: ReadThroughCache[str] = ReadThroughCache(ttl_seconds=10, clock=clock)
    loads = 0

    async def loader() -> str:
        nonlocal loads
        loads += 1
        return "body"

    await cache.get_or_load("k", loader)
    clock.now = 9.0
    await cache.get_or_load("k", loader)  # still fresh
    assert loads == 1
    clock.now = 10.0
    await cache.get_or_load("k", loader)  # expired at the TTL boundary
    assert loads == 2


async def test_failed_load_is_not_cached():
    cache: ReadThroughCache[str] = ReadThroughCache(ttl_seconds=60)
    attempts = 0

    async def flaky() -> str:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("provider down")
        return "ok"

    with pytest.raises(RuntimeError):
        await cache.get_or_load("k", flaky)
    assert await cache.get_or_load("k", flaky) == "ok"
    assert attempts == 2


async def test_stampede_single_load():
    cache: ReadThroughCache[str] = ReadThroughCache(ttl_seconds=60)
    loads = 0

    async def slow() -> str:
        nonlocal loads
        loads += 1
        await asyncio.sleep(0.05)
        return "body"

    key = ("L-001", "beginner", 1)
    results = await asyncio.gather(*(cache.get_or_load(key, slow) for _ in range(20)))
    assert loads == 1
    assert results == ["body"] * 20


async def test_invalidation_during_a_load_is_not_stored():
    cache: ReadThroughCache[str] = ReadThroughCache(ttl_seconds=60)

    async def loader_with_race() -> str:
        cache.invalidate("k")  # a review decision lands while this load is in flight
        return "stale"

    assert await cache.get_or_load("k", loader_with_race) == "stale"  # caller gets what it loaded

    async def fresh() -> str:
        return "fresh"

    assert await cache.get_or_load("k", fresh) == "fresh"  # the stale value was not stored
