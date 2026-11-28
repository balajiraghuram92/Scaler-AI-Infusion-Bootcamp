"""Nova's research round: search, keep only trusted, recent and relevant hits. Scraping is a later step (Phase 6)."""

from __future__ import annotations

from datetime import date

from app.config import RELEVANCE_MIN
from app.core.schemas import ResearchRoundResult
from app.search.base import SearchClient
from app.tools.relevance import relevance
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
) -> ResearchRoundResult:
    if not query.strip():
        raise ValueError("research_round needs a non-empty query.")
    hits = await search.search(query, max_results)
    filtered = filter_trusted(hits, allowlist, max_age_days, today)
    relevant = [hit for hit in filtered.kept if relevance(query, hit) >= RELEVANCE_MIN]
    dropped = len(filtered.dropped) + len(filtered.kept) - len(relevant)
    return ResearchRoundResult(round_no=round_no, query=query, kept=relevant, dropped=dropped)
