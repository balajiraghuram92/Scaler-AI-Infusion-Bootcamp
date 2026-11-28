"""Scrape step: concurrency limit, timeouts, partial failure, and the all-failed stop. Offline. Phase 6 tests."""

from __future__ import annotations

import asyncio
import inspect

import pytest

from app.core.errors import ResearchStepFailed
from app.core.schemas import SearchHit
from app.tools.research import research_round
from app.tools.scrape import scrape_sources

HITS = [
    SearchHit(url="https://trusted-labs.example/a", title="A"),
    SearchHit(url="https://gov-stats.example/b", title="B"),
]


class OkFetcher:
    async def fetch_text(self, url: str) -> str:
        return f"text of {url}"


class BrokenFetcher:
    async def fetch_text(self, url: str) -> str:
        raise ValueError(f"Not a text page: {url}")


class SlowFetcher:
    async def fetch_text(self, url: str) -> str:
        await asyncio.sleep(1)
        return "too late"


class CountingFetcher:
    def __init__(self) -> None:
        self.in_flight = 0
        self.peak = 0

    async def fetch_text(self, url: str) -> str:
        self.in_flight += 1
        self.peak = max(self.peak, self.in_flight)
        await asyncio.sleep(0.01)
        self.in_flight -= 1
        return "ok"


class OneBadFetcher:
    async def fetch_text(self, url: str) -> str:
        if url.endswith("/b"):
            raise ValueError("Not a text page")
        return "good"


def test_all_hits_scraped_when_every_fetch_works():
    report = asyncio.run(scrape_sources(HITS, OkFetcher()))
    assert set(report.texts) == {hit.url for hit in HITS}
    assert report.failed == {}


def test_partial_failure_is_reported_not_raised():
    report = asyncio.run(scrape_sources(HITS, OneBadFetcher()))
    assert list(report.texts) == ["https://trusted-labs.example/a"]
    assert "ValueError" in report.failed["https://gov-stats.example/b"]


def test_all_failed_stops_the_step_with_the_research_failure_error():
    with pytest.raises(ResearchStepFailed, match="0 of 2 succeeded"):
        asyncio.run(scrape_sources(HITS, BrokenFetcher()))


def test_slow_pages_time_out_and_count_as_failures():
    with pytest.raises(ResearchStepFailed):
        asyncio.run(scrape_sources(HITS, SlowFetcher(), timeout_s=0.01))


def test_concurrency_limit_is_respected():
    fetcher = CountingFetcher()
    hits = [SearchHit(url=f"https://trusted-labs.example/{i}") for i in range(6)]
    report = asyncio.run(scrape_sources(hits, fetcher, concurrency=2))
    assert len(report.texts) == 6
    assert fetcher.peak <= 2


def test_research_round_does_not_fetch_any_more():
    # Fix pass: the old research_round fetched inside every round, so the same URL was fetched again later.
    assert "fetcher" not in inspect.signature(research_round).parameters
