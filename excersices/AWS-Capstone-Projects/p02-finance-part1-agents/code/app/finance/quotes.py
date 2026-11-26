"""Grounding check: a quote in the summary must appear in the transcript (whitespace-insensitive)."""


def _squash(text: str) -> str:
    return " ".join(text.split())


def split_quotes(quotes: list[str], transcript: str) -> tuple[list[str], list[str]]:
    """Return (kept, rejected). A quote is kept only if it is a substring of the transcript."""
    haystack = _squash(transcript)
    kept: list[str] = []
    rejected: list[str] = []
    for quote in quotes:
        needle = _squash(quote)
        if needle and needle in haystack:
            kept.append(quote)
        else:
            rejected.append(quote)
    return kept, rejected
