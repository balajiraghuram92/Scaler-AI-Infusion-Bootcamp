"""Tokens and term coverage. Pure Python: no model calls, so the same input always gives the same score.

Word forms are matched by stripping a plural ('es' after s, x, ch, sh; else 's'), then an 'ing' or 'ed'
ending, so 'passes' matches 'pass', 'refunded' matches 'refund' and 'bikes' matches 'bike'. This is not a
real stemmer. Irregular forms and synonyms still miss ('charged' vs 'charge', 'cancel' vs 'cancellation').
Embeddings are the later fix.
"""

import re

STOPWORDS = frozenset({
    "a", "about", "all", "an", "and", "any", "are", "at", "be", "been", "by", "can", "do", "does",
    "for", "from", "has", "have", "had", "how", "i", "if", "in", "into", "is", "it", "its", "me",
    "much", "my", "no", "not", "of", "on", "or", "so", "than", "that", "the", "their", "then",
    "there", "they", "this", "to", "was", "were", "what", "when", "where", "which", "who", "why",
    "will", "with", "you", "your",
})
_WORD = re.compile(r"[a-z0-9]+")
MIN_STEM = 3  # a stem keeps at least this many letters, so 'need', 'bus' and 'thing' stay whole


SIBILANT_ES = ("sses", "shes", "ches", "xes")  # 'passes' -> 'pass', 'matches' -> 'match', 'boxes' -> 'box'


def _stem(word: str) -> str:
    """'bikes' -> 'bike', 'passes' -> 'pass', 'refunded' -> 'refund', 'meetings' -> 'meet'.

    Words ending in 'ss' keep the 's'. 'bases' stays 'base', because 'es' is stripped only after a sibilant.
    """
    if word.endswith(SIBILANT_ES) and len(word) - 2 >= MIN_STEM:
        word = word[:-2]
    elif word.endswith("s") and not word.endswith("ss") and len(word) - 1 >= MIN_STEM:
        word = word[:-1]
    for suffix in ("ing", "ed"):
        if word.endswith(suffix) and len(word) - len(suffix) >= MIN_STEM:
            return word[: -len(suffix)]
    return word


def content_terms(text: str) -> set[str]:
    """Lower-cased, stop-word-free, lightly stemmed terms of a text."""
    return {_stem(word) for word in _WORD.findall(text.lower()) if word not in STOPWORDS}


def coverage(terms: set[str], text: str) -> float:
    """Share of `terms` that also appear in `text`. Returns 0.0 when there are no terms."""
    if not terms:
        return 0.0
    return len(terms & content_terms(text)) / len(terms)
