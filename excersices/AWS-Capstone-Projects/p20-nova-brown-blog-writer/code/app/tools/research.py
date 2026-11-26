"""Nova's research round: search, keep only trusted and recent hits, optionally fetch excerpts."""

from __future__ import annotations

from datetime import date

from app.core.schemas import ResearchRoundResult
from app.fetch import PageFetcher
from app.search.base import SearchClient
from app.tools.trusted import filter_trusted


async def research_round(
    query: str,
    round_no: int,
    search: SearchClient,
    *,
    allowlist: frozenset[str],
    max_age_days: int,
    today: date,
    max_results: int = 5,
    fetcher: PageFetcher | None = None,
) -> ResearchRoundResult:
    if not query.strip():
        raise ValueError("research_round needs a non-empty query.")
    hits = await search.search(query, max_results)
    filtered = filter_trusted(hits, allowlist, max_age_days, today)
    kept = filtered.kept
    if fetcher is not None:  # fetch only hits that already passed the allowlist
        kept = [hit.model_copy(update={"excerpt": await fetcher.fetch_text(hit.url)}) for hit in kept]
    return ResearchRoundResult(
        round_no=round_no,
        query=query,
        kept=kept,
        dropped=len(filtered.dropped),
    )
