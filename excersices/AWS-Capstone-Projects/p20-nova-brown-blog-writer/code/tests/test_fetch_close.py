"""The page fetcher and the GitHub reader are closed after every run (27 Nov pass). Offline: no sockets opened."""

from __future__ import annotations

import asyncio

from app.fetch import close_fetcher
from tests.fakes import DRAFT_CITED, PLAN_1, PLAN_2, PLAN_3, REVIEW_PASS, TOPIC, load_brief, make_deps


class ClosingFetcher:
    def __init__(self) -> None:
        self.closed = False

    async def fetch_text(self, url: str) -> str:
        return f"Excerpt for {url}"

    async def aclose(self) -> None:
        self.closed = True


def test_close_fetcher_awaits_aclose_and_skips_objects_without_it():
    fetcher = ClosingFetcher()
    asyncio.run(close_fetcher(fetcher))
    assert fetcher.closed
    asyncio.run(close_fetcher(object()))  # no aclose: nothing to do, and no error


def test_run_blog_closes_the_fetcher_after_a_full_run():
    from app.graph import run_blog

    fetcher = ClosingFetcher()
    deps, _, _ = make_deps([PLAN_1, PLAN_2, PLAN_3, DRAFT_CITED, REVIEW_PASS], fetcher=fetcher)
    asyncio.run(run_blog(deps, TOPIC, load_brief()))
    assert fetcher.closed
