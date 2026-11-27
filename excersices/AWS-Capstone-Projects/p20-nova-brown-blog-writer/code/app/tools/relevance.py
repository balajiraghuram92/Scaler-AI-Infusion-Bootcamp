"""Relevance of a search hit to a query, and the choice of which kept sources to scrape. Pure functions, no LLM."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from app.core.schemas import SearchHit

STOPWORDS = frozenset(
    {"a", "an", "and", "are", "as", "at", "by", "for", "from", "how", "in", "is", "of", "on",
     "or", "the", "this", "to", "what", "why", "with"}
)
WORD_RE = re.compile(r"[a-z0-9]+")


def terms(text: str) -> set[str]:
    return {word for word in WORD_RE.findall(text.lower()) if len(word) > 1 and word not in STOPWORDS}


def relevance(query: str, hit: SearchHit) -> float:
    """Share of the query's terms that appear in the hit's title and snippet, from 0.0 to 1.0."""
    query_terms = terms(query)
    if not query_terms:
        return 0.0
    return len(query_terms & terms(f"{hit.title} {hit.snippet}")) / len(query_terms)


def select_for_scrape(hits: list[SearchHit], query: str, max_sources: int) -> list[SearchHit]:
    """Best hit per domain first, then the rest. Within each group the most relevant comes first."""
    ranked = sorted(hits, key=lambda hit: relevance(query, hit), reverse=True)
    picked: list[SearchHit] = []
    leftovers: list[SearchHit] = []
    seen_domains: set[str] = set()
    for hit in ranked:
        domain = urlparse(hit.url).hostname or ""
        if domain in seen_domains:
            leftovers.append(hit)
        else:
            seen_domains.add(domain)
            picked.append(hit)
    return (picked + leftovers)[:max_sources]
