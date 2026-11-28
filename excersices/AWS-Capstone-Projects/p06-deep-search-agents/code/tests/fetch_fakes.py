"""Fake web for the fetch tests: an httpx.MockTransport over a dict of paths. Shared by test_fetch_pinning.py and
test_fetch_retry.py. Imports only httpx and the app's config and fetch tool, so it works from P11 onward."""
import asyncio
from collections.abc import Callable
from datetime import date

import httpx

from app.config import DEFAULT_TRUST_CONFIG
from app.sources.domains import load_trust_config
from app.tools.fetch import HttpxFetchTool

TODAY = date(2026, 11, 27)
PUBLIC = "93.184.216.34"  # a documentation address; IP literals never touch DNS
ROBOTS_OK = "User-agent: *\nDisallow: /private\n"
TEXT = {"content-type": "text/plain"}


async def no_sleep(seconds: float) -> None:
    return None


def site(pages: dict, seen: list) -> Callable[[httpx.Request], httpx.Response]:
    """A fake web: pages maps a path to (status, headers, body). Every request is recorded in seen."""

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        status, headers, body = pages.get(request.url.path, (404, {}, "missing"))
        return httpx.Response(status, headers=headers, text=body)

    return handler


def make_tool(handler, sleeps: list[float] | None = None, resolve=None, pacer=None) -> HttpxFetchTool:
    async def sleep(seconds: float) -> None:
        if sleeps is not None:
            sleeps.append(seconds)

    kwargs = {"transport": httpx.MockTransport(handler), "sleep": sleep}
    if resolve is not None:
        kwargs["resolve"] = resolve
    if pacer is not None:
        kwargs["pacer"] = pacer
    return HttpxFetchTool(load_trust_config(DEFAULT_TRUST_CONFIG), **kwargs)


def fetch(tool: HttpxFetchTool, url: str):
    return asyncio.run(tool.fetch(url, TODAY))
