"""P11. Fetch hardening, part 2, offline: transient errors (503) are retried with backoff, a 404 is not, the retries stop after
three attempts, Last-Modified becomes the last-updated date, and a non-transient error stops the retry loop at once."""
import asyncio

import httpx
import pytest

from app.tools.retry import Retryable, with_retries
from tests.fetch_fakes import PUBLIC, ROBOTS_OK, TEXT, fetch, make_tool, no_sleep, site


def test_a_503_is_retried_with_backoff_and_then_succeeds():
    calls = {"n": 0}
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text=ROBOTS_OK)
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(503)
        return httpx.Response(200, headers=TEXT, text="ok")

    page = fetch(make_tool(handler, sleeps), f"http://{PUBLIC}/page")
    assert page.text == "ok"
    assert calls["n"] == 3
    assert sleeps == [0.5, 1.0]


def test_a_404_is_not_retried():
    sleeps: list[float] = []
    with pytest.raises(httpx.HTTPStatusError):
        fetch(make_tool(site({"/robots.txt": (200, {}, ROBOTS_OK)}, []), sleeps), f"http://{PUBLIC}/gone")
    assert sleeps == []


def test_retries_stop_after_three_attempts_with_the_retryable_error():
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text=ROBOTS_OK)
        return httpx.Response(503)

    with pytest.raises(Retryable):
        fetch(make_tool(handler, sleeps), f"http://{PUBLIC}/busy")
    assert sleeps == [0.5, 1.0]


def test_last_modified_is_read_as_the_last_updated_date():
    from datetime import date

    pages = {"/page": (200, {**TEXT, "last-modified": "Wed, 04 Mar 2026 10:00:00 GMT"}, "ok")}
    page = fetch(make_tool(site(pages, [])), f"http://{PUBLIC}/page")
    assert page.last_updated == date(2026, 3, 4)


def test_with_retries_raises_a_non_transient_error_at_once():
    attempts: list[int] = []

    async def call() -> None:
        attempts.append(1)
        raise ValueError("bad input")

    with pytest.raises(ValueError):
        asyncio.run(with_retries(call, sleep=no_sleep))
    assert len(attempts) == 1
