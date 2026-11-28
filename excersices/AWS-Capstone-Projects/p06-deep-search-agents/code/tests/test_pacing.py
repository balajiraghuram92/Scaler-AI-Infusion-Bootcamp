"""Per-host politeness (DESIGN section 12, item 9): a gap between two requests to one host, no delay for another host, and every
request paced (robots.txt, pages and retries). Offline: a fake clock whose sleep moves it forward, and a fake web."""
import asyncio

import httpx
import pytest

from app.tools.pacing import HostPacer
from tests.fetch_fakes import PUBLIC, ROBOTS_OK, TEXT, fetch, make_tool

OTHER = "93.184.216.35"


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


class RecordingPacer:
    def __init__(self) -> None:
        self.urls: list[str] = []

    async def wait_turn(self, url: str) -> float:
        self.urls.append(url)
        return 0.0


def test_the_second_request_to_one_host_waits_the_gap():
    clock = FakeClock()
    pacer = HostPacer(1.0, clock=clock, sleep=clock.sleep)
    first = asyncio.run(pacer.wait_turn(f"http://{PUBLIC}/a"))
    second = asyncio.run(pacer.wait_turn(f"http://{PUBLIC}/b"))
    assert first == 0.0 and second == 1.0
    assert clock.sleeps == [1.0]


def test_another_host_is_not_held_back():
    clock = FakeClock()
    pacer = HostPacer(1.0, clock=clock, sleep=clock.sleep)
    asyncio.run(pacer.wait_turn(f"http://{PUBLIC}/a"))
    assert asyncio.run(pacer.wait_turn(f"http://{OTHER}/a")) == 0.0
    assert clock.sleeps == []


def test_a_request_that_arrives_after_the_gap_does_not_wait():
    clock = FakeClock()
    pacer = HostPacer(1.0, clock=clock, sleep=clock.sleep)
    asyncio.run(pacer.wait_turn(f"http://{PUBLIC}/a"))
    clock.now = 5.0
    assert asyncio.run(pacer.wait_turn(f"http://{PUBLIC}/b")) == 0.0


def test_a_zero_gap_never_waits():
    clock = FakeClock()
    pacer = HostPacer(0.0, clock=clock, sleep=clock.sleep)
    for _ in range(3):
        assert asyncio.run(pacer.wait_turn(f"http://{PUBLIC}/a")) == 0.0
    assert clock.sleeps == []


def test_a_negative_gap_is_refused():
    with pytest.raises(ValueError):
        HostPacer(-1.0)


def test_every_request_is_paced_including_robots_and_retries():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text=ROBOTS_OK)
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(503)
        return httpx.Response(200, headers=TEXT, text="ok")

    pacer = RecordingPacer()
    page = fetch(make_tool(handler, pacer=pacer), f"http://{PUBLIC}/page")
    assert page.text == "ok"
    assert pacer.urls == [f"http://{PUBLIC}/robots.txt", f"http://{PUBLIC}/page", f"http://{PUBLIC}/page"]
