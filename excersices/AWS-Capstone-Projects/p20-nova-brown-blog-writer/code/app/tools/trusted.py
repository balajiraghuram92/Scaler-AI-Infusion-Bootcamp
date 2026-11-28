"""Deterministic trusted-source filter. Pure function: `today` is an argument, never read from the clock here."""

from __future__ import annotations

from datetime import date, timedelta
from urllib.parse import urlparse

from app.core.schemas import DroppedHit, FilterResult, SearchHit
from app.tools.injection import flag_instruction_text


def parse_day(value: str | None) -> date:
    """ISO date string from a tool call, or the real today when not given."""
    return date.fromisoformat(value) if value else date.today()


def host_allowed(url: str, allowlist: frozenset[str]) -> bool:
    """Exact host or a subdomain, matched on a dot boundary: 'x.evil-trusted-labs.example' never matches."""
    host = (urlparse(url).hostname or "").lower()
    return any(host == domain or host.endswith("." + domain) for domain in allowlist)


def filter_trusted(
    hits: list[SearchHit],
    allowlist: frozenset[str],
    max_age_days: int,
    today: date,
) -> FilterResult:
    cutoff = today - timedelta(days=max_age_days)
    kept: list[SearchHit] = []
    dropped: list[DroppedHit] = []
    for hit in hits:
        if not host_allowed(hit.url, allowlist):
            dropped.append(DroppedHit(url=hit.url, reason="domain not on allowlist"))
        elif hit.published is None:
            dropped.append(DroppedHit(url=hit.url, reason="no published date"))
        elif hit.published < cutoff or hit.published > today:
            dropped.append(DroppedHit(url=hit.url, reason="outside freshness window"))
        elif flag_instruction_text(f"{hit.title} {hit.snippet}"):
            dropped.append(DroppedHit(url=hit.url, reason="instruction-like text"))
        else:
            kept.append(hit)
    return FilterResult(kept=kept, dropped=dropped)
