"""Source checks in plain Python: URL and domain normalisation, duplicate removal, freshness window, syndicated copies."""
import hashlib
import re
from datetime import date, timedelta
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.schemas import SearchHit

TRACKING_KEYS = {"fbclid", "gclid"}


def domain_of(url: str) -> str:
    """Last two labels of the host, so www.news.example.test and example.test match.

    Public-suffix rules are not applied (see ADR-002): .co.uk publishers collapse into one domain.
    """
    host = (urlsplit(url).hostname or "").lower()
    labels = host.removeprefix("www.").split(".")
    return ".".join(labels[-2:])


def normalize_url(url: str) -> str:
    """Key for duplicate detection: lower-case scheme and host, no trailing slash, no utm_ or click-id, no fragment."""
    parts = urlsplit(url.strip())
    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.startswith("utm_") and key not in TRACKING_KEYS
    ]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(sorted(query)), ""))


def window_reason(published: date | None, as_of: date, max_age_days: int) -> str | None:
    """None when the date is inside [as_of - max_age_days, as_of]; otherwise why the source is dropped."""
    if published is None:
        return "undated"
    if published > as_of:
        return "future"
    if published < as_of - timedelta(days=max_age_days):
        return "stale"
    return None


def admit(
    hits: list[SearchHit], as_of: date, max_age_days: int
) -> tuple[list[SearchHit], dict[str, int]]:
    """Drop duplicate URLs first, then apply the freshness window. Returns the kept hits and drop counts."""
    dropped = {"duplicate_url": 0, "undated": 0, "future": 0, "stale": 0}
    seen: set[str] = set()
    kept: list[SearchHit] = []
    for hit in hits:
        key = normalize_url(hit.url)
        if key in seen:
            dropped["duplicate_url"] += 1
            continue
        seen.add(key)
        reason = window_reason(hit.published, as_of, max_age_days)
        if reason is not None:
            dropped[reason] += 1
            continue
        kept.append(hit)
    return kept, dropped


def distinct_domains(hits: list[SearchHit]) -> set[str]:
    return {domain_of(hit.url) for hit in hits}


def copy_keys(title: str, text: str) -> set[str]:
    """Keys that mark a syndicated copy: the normalised title, and a hash of the normalised text.
    Two hits that share a key are one story. An empty title or text gives no key, so it never matches."""
    keys: set[str] = set()
    title_words = " ".join(re.findall(r"\w+", title.casefold()))
    if title_words:
        keys.add(f"title:{title_words}")
    text_words = " ".join(re.findall(r"\w+", text.casefold()))
    if text_words:
        keys.add("text:" + hashlib.sha256(text_words.encode("utf-8")).hexdigest())
    return keys


def independent_domains(hits: list[SearchHit]) -> set[str]:
    """Domains of the hits, where a syndicated copy adds no domain. Hits are read in order (S1 first). A hit that
    shares a key with an earlier hit is a copy, and its keys are recorded too, so a chain of copies collapses."""
    seen: set[str] = set()
    domains: set[str] = set()
    for hit in hits:
        keys = copy_keys(hit.title, hit.text)
        if not keys & seen:
            domains.add(domain_of(hit.url))
        seen |= keys
    return domains
