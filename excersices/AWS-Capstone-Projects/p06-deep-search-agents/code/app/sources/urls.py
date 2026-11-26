"""URL normalisation and de-duplication, so one page fetched by two checks is one source."""
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.schemas import SearchHit

TRACKING_KEYS = frozenset({"fbclid", "gclid"})


def normalize_url(url: str) -> str:
    """Lower-case scheme and host, no trailing slash, no utm_ or click-id parameters, no fragment."""
    parts = urlsplit(url.strip())
    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.startswith("utm_") and key not in TRACKING_KEYS
    ]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(sorted(query)), ""))


def unique_hits(hits: list[SearchHit]) -> list[SearchHit]:
    """Keep the first hit for each normalised URL, in the order the search returned them."""
    seen: set[str] = set()
    kept: list[SearchHit] = []
    for hit in hits:
        key = normalize_url(hit.url)
        if key not in seen:
            seen.add(key)
            kept.append(hit)
    return kept
