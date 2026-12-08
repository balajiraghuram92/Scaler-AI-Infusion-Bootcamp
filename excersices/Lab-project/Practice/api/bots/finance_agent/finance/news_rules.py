"""Deterministic news checks, run before the LLM judge (ADR-007).

The desk's rules for the news digest (Lab 2E): one trusted source, a two-day window ending on the as-of date,
and a source id for every bullet. The memo prints the link for each cited item. Fixture sources stand in for
"Reuters only" (ADR-005).
"""

import datetime
import re

from bots.finance_agent.finance.schemas import NewsItem

ALLOWED_SOURCES = frozenset({"Harbor Wire (fictional)"})  # stands in for "Reuters only" in this fictional build
WINDOW_DAYS = 2
CITATION = re.compile(r"\[(N\d+)\]")


def check_news_draft(
    bullets: list[str],
    news: list[NewsItem],
    as_of: datetime.date,
    allowed_sources: frozenset[str] = ALLOWED_SOURCES,
) -> list[str]:
    """Return one message per problem. An empty list means every bullet passes the three rules."""
    by_id = {item.id: item for item in news}
    start = as_of - datetime.timedelta(days=WINDOW_DAYS)
    problems: list[str] = []
    for bullet in bullets:
        ids = CITATION.findall(bullet)
        if not ids:
            problems.append(f"no source id in bullet: {bullet[:60]}")
        for item_id in ids:
            item = by_id.get(item_id)
            if item is None:
                problems.append(f"unknown source {item_id}")
            elif not start <= item.date <= as_of:
                problems.append(f"{item_id} is dated {item.date}, outside {start} to {as_of}")
            elif item.source not in allowed_sources:
                problems.append(f"{item_id} comes from {item.source}, which is not an allowed source")
    return problems
