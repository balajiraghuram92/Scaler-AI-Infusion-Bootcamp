"""Tokenizer, stopwords and coverage. Shared by the in-memory store and the grade node."""

from __future__ import annotations

import re

_WORD = re.compile(r"[a-z0-9]+")

STOPWORDS = frozenset(
    {
        "a", "about", "am", "an", "and", "are", "as", "at", "be", "but", "by", "can",
        "did", "do", "does", "each", "explain", "for", "from", "how", "i", "if", "in",
        "is", "it", "its", "me", "my", "of", "on", "or", "so", "tell", "that", "the",
        "there", "this", "to", "was", "what", "when", "where", "which", "who", "why",
        "will", "with", "you", "your",
    }
)


def tokenize(text: str) -> set[str]:
    """Lowercase word set. No stemming, on purpose: the grade must be easy to explain."""
    return set(_WORD.findall(text.lower()))


def query_terms(query: str) -> frozenset[str]:
    """Query words minus stopwords."""
    return frozenset(word for word in _WORD.findall(query.lower()) if word not in STOPWORDS)


def coverage(terms: frozenset[str], text: str) -> float:
    """Share of query terms that appear in the text, from 0.0 to 1.0."""
    if not terms:
        return 0.0
    return len(terms & tokenize(text)) / len(terms)
