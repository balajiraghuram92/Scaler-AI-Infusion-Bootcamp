"""Copy detection. Two pages whose text overlaps by at least JACCARD_COPY (5-word shingles) are one origin. The better
page (lower tier, then earlier date, then URL) is the origin; its copy adds no independent vote (ADR-006)."""
import re
from collections.abc import Callable, Iterable
from datetime import date

from app.schemas import PageRecord

SHINGLE_WORDS = 5
JACCARD_COPY = 0.8
_WORD = re.compile(r"[a-z0-9$%.]+")


def shingles(text: str, k: int = SHINGLE_WORDS) -> frozenset[str]:
    words = _WORD.findall(text.lower())
    if not words:
        return frozenset()
    return frozenset(" ".join(words[i : i + k]) for i in range(max(1, len(words) - k + 1)))


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def origin_domains(pages: Iterable[PageRecord], tier_of: Callable[[str], int]) -> dict[str, str]:
    """URL -> domain of its origin. Pages are visited best first, so an origin is always seen before its copies."""
    ranked = sorted(pages, key=lambda p: (tier_of(p.domain), p.published or date.max, p.url))
    origins: list[PageRecord] = []
    result: dict[str, str] = {}
    for page in ranked:
        match = next((o for o in origins if jaccard(page.shingles, o.shingles) >= JACCARD_COPY), None)
        if match is None:
            origins.append(page)
            result[page.url] = page.domain
        else:
            result[page.url] = match.domain
    return result
