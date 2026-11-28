"""Scrape the selected sources with a concurrency limit and a timeout. The step stops if none of them succeed."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

import httpx

from app.core.errors import require_some
from app.core.schemas import SearchHit
from app.fetch import PageFetcher


@dataclass
class ScrapeReport:
    texts: dict[str, str] = field(default_factory=dict)   # url -> cleaned text
    failed: dict[str, str] = field(default_factory=dict)  # url -> one-line reason


async def scrape_sources(
    hits: list[SearchHit],
    fetcher: PageFetcher,
    *,
    timeout_s: float = 10.0,
    concurrency: int = 4,
) -> ScrapeReport:
    semaphore = asyncio.Semaphore(concurrency)

    async def one(url: str) -> tuple[str, str | None, str]:
        async with semaphore:
            try:
                text = await asyncio.wait_for(fetcher.fetch_text(url), timeout_s)
                return url, text, ""
            except (httpx.HTTPError, ValueError, TimeoutError) as exc:
                return url, None, f"{type(exc).__name__}: {exc}"

    results = await asyncio.gather(*(one(hit.url) for hit in hits))
    report = ScrapeReport()
    for url, text, error in results:
        if text is None:
            report.failed[url] = error
        else:
            report.texts[url] = text
    require_some("scrape", ok=len(report.texts), total=len(hits))  # all failed: stop the run
    return report
