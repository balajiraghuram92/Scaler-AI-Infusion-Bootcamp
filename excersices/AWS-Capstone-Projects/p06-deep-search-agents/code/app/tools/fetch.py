"""Fetch interface. Production uses httpx.AsyncClient (plain REST, not an LLM call). Every hop is checked before its request:
robots.txt (security/robots.py), then the SSRF guard (security/ssrf.py). The connection is pinned to the address the guard
checked, and redirects are followed by hand, so each hop is checked again (ADR-011). Transient errors are retried (tools/retry.py).
Tests pass an httpx.MockTransport and a fake resolver, so the same code runs offline."""
import asyncio
import re
from datetime import date
from functools import partial
from typing import Protocol
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx

from app.schemas import FetchedPage
from app.security.robots import USER_AGENT, RobotsDisallowed, allow_all, deny_all, is_allowed, parse_robots
from app.security.ssrf import Resolver, UnsafeURL, check_url, is_ip_literal, resolve_host
from app.sources.domains import TrustConfig
from app.tools.pacing import HostPacer
from app.tools.retry import RETRY_STATUS, Retryable, with_retries
from app.tools.search import parse_date

MAX_CHARS = 300_000
MAX_HOPS = 3
REDIRECT_STATUS = frozenset({301, 302, 303, 307, 308})
SCRIPT_RE = re.compile(r"(?is)<(script|style)\b.*?</\1>")
TAG_RE = re.compile(r"<[^>]+>")


class TooManyHops(Exception):
    """The page redirected more than MAX_HOPS times."""


def html_to_text(raw: str) -> str:
    """Drop scripts and styles, turn tags into line breaks, keep non-empty lines."""
    text = TAG_RE.sub("\n", SCRIPT_RE.sub(" ", raw))
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


class FetchTool(Protocol):
    async def fetch(self, url: str, today: date) -> FetchedPage: ...


class HttpxFetchTool:
    """Fetches one page. The published date comes from the search hit; last_updated from the Last-Modified header."""

    def __init__(
        self,
        trust: TrustConfig,
        timeout_s: float = 10.0,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        sleep=asyncio.sleep,
        resolve: Resolver = resolve_host,
        pacer: HostPacer | None = None,
    ) -> None:
        self._trust = trust
        self._pacer = pacer
        self._timeout_s = timeout_s
        self._transport = transport
        self._sleep = sleep
        self._resolve = resolve
        self._robots: dict[str, object] = {}  # origin -> parsed robots.txt, for this run only

    async def fetch(self, url: str, today: date) -> FetchedPage:
        async with httpx.AsyncClient(timeout=self._timeout_s, follow_redirects=False, transport=self._transport) as client:
            response, final_url = await self._follow(client, url)
        raw = response.text[:MAX_CHARS]
        is_html = "html" in response.headers.get("content-type", "")
        return FetchedPage(
            url=final_url,
            domain=self._trust.domain_of(final_url),
            fetched=today,
            published=None,
            last_updated=parse_date(response.headers.get("last-modified")),
            text=html_to_text(raw) if is_html else raw,
        )

    async def _follow(self, client: httpx.AsyncClient, url: str) -> tuple[httpx.Response, str]:
        current = url
        for _ in range(MAX_HOPS + 1):
            await self._assert_robots(client, current)
            response = await with_retries(partial(self._get, client, current), sleep=self._sleep)
            if response.status_code in REDIRECT_STATUS and "location" in response.headers:
                current = urljoin(current, response.headers["location"])
                continue
            response.raise_for_status()
            return response, current
        raise TooManyHops(f"more than {MAX_HOPS} redirects")

    async def _get(self, client: httpx.AsyncClient, url: str) -> httpx.Response:
        if self._pacer is not None:
            await self._pacer.wait_turn(url)  # politeness: one host, one request per gap (DESIGN section 12, item 9)
        response = await self._pinned_get(client, url)
        if response.status_code in RETRY_STATUS:
            raise Retryable(f"status {response.status_code}")
        return response

    async def _pinned_get(self, client: httpx.AsyncClient, url: str) -> httpx.Response:
        """One request to the address the guard checked. The Host header and TLS name stay the hostname."""
        address = await check_url(url, self._resolve)
        parts = urlsplit(url)
        host = parts.hostname or ""
        netloc = f"[{address}]" if ":" in address else address
        if parts.port:
            netloc += f":{parts.port}"
        pinned = urlunsplit((parts.scheme, netloc, parts.path or "/", parts.query, ""))
        headers = {"User-Agent": USER_AGENT}
        extensions: dict[str, str] = {}
        if not is_ip_literal(host):
            headers["Host"] = parts.netloc
            extensions["sni_hostname"] = host
        return await client.get(pinned, headers=headers, extensions=extensions)

    async def _assert_robots(self, client: httpx.AsyncClient, url: str) -> None:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self._robots:
            self._robots[origin] = await self._load_robots(client, origin)
        if not is_allowed(self._robots[origin], url):
            raise RobotsDisallowed("robots.txt does not allow this page for our user agent")

    async def _load_robots(self, client: httpx.AsyncClient, origin: str):
        try:
            response = await with_retries(partial(self._get, client, origin + "/robots.txt"), sleep=self._sleep)
        except UnsafeURL:
            raise
        except Exception:
            return deny_all()  # could not read robots.txt: do not read the site
        if response.status_code == 200:
            return parse_robots(response.text)
        if 400 <= response.status_code < 500:
            return allow_all()
        return deny_all()
