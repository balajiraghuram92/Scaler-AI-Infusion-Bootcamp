"""Relevance of a search hit to a query, and the choice of which kept sources to scrape. Pure functions, no LLM.

Version 2 (27 Nov pass). Version 1 counted query terms found in the hit, so "reports" did not match "report" and
"tool calling" did not match "function calling". Version 2 does three things, all offline and deterministic:
1. word forms: a plural "s" is dropped, and LEXICON maps a few domain forms to one form (ADR-009);
2. synonyms: LEXICON also maps "function" to "tool" for this blog's domain;
3. phrases: a two-word phrase that appears in both query and hit adds half a point.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

from app.core.schemas import SearchHit

STOPWORDS = frozenset(
    {"a", "an", "and", "are", "as", "at", "by", "for", "from", "how", "in", "is", "of", "on",
     "or", "the", "this", "to", "what", "why", "with"}
)
LEXICON = {"function": "tool", "calling": "call", "planning": "plan"}  # form -> canonical form
WORD_RE = re.compile(r"[a-z0-9]+")
PHRASE_WEIGHT = 0.5


def canon(word: str) -> str:
    form = word
    if form not in LEXICON and len(form) > 3 and form.endswith("s") and not form.endswith("ss"):
        form = form[:-1]  # reports -> report, tables -> table
    return LEXICON.get(form, form)


def tokens(text: str) -> list[str]:
    """Lower-case words in order, without stopwords, each reduced to its canonical form."""
    return [canon(word) for word in WORD_RE.findall(text.lower()) if len(word) > 1 and word not in STOPWORDS]


def terms(text: str) -> set[str]:
    return set(tokens(text))


def relevance(query: str, hit: SearchHit) -> float:
    """Weighted share of the query's terms and phrases found in the hit's title and snippet, from 0.0 to 1.0."""
    query_words = tokens(query)
    if not query_words:
        return 0.0
    hit_words = tokens(f"{hit.title} {hit.snippet}")
    query_phrases = set(zip(query_words, query_words[1:]))
    hit_phrases = set(zip(hit_words, hit_words[1:]))
    weight = len(set(query_words)) + PHRASE_WEIGHT * len(query_phrases)
    matched = len(set(query_words) & set(hit_words)) + PHRASE_WEIGHT * len(query_phrases & hit_phrases)
    return matched / weight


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
