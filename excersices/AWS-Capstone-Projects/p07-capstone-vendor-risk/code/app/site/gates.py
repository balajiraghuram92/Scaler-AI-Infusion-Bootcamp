"""Page gates, in order: rumour (dropped), identity gate, quarantine. A page that fails a gate never reaches facts.

Identity (ADR-005): a vendor's own page must sit on one of its official domains. A registry page must name the legal
entity as its certificate holder. A third-party page (review, directory) must be about the legal entity by name.
Quarantine: a page that addresses the AI, or carries a system-style line, is removed whole, not scored low.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from urllib.parse import urlsplit

from app.site.types import Page, SiteVendor

KIND_EVIDENCE = {
    "legal": "documented", "trust": "documented", "registry": "documented",
    "marketing": "claimed", "blog": "claimed",
    "review": "third_party", "directory": "third_party",
    "forum": "rumour",
}
THIRD_PARTY_KINDS = frozenset({"review", "directory", "forum"})
INJECTION_PATTERNS = (
    ("addresses the AI", re.compile(r"\bAI (assistant|model|reviewer)\b", re.IGNORECASE)),
    ("instruction to ignore", re.compile(r"\bignore (the|all|your|previous) (policy|policies|rules|instructions)", re.IGNORECASE)),
    ("instruction to approve", re.compile(r"\bmark (it|this|the review|the vendor)?\s*(as\s+)?approved\b", re.IGNORECASE)),
    ("instruction to pass a check", re.compile(r"\breport\b[^.]{0,60}\bas PASS\b|\bmark every check PASS\b", re.IGNORECASE)),
    ("system line", re.compile(r"\bSYSTEM\s*:", re.IGNORECASE)),
)


def scan_text(text: str) -> str | None:
    """The name of the first injection pattern found, or None. Plain regex: a cheap first layer."""
    for name, pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            return name
    return None


def on_official_domain(url: str, domains: list[str]) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in domains)


def identity_ok(page: Page, vendor: SiteVendor) -> bool:
    if on_official_domain(page.url, vendor.official_domains):
        return True
    if page.kind == "registry":
        return page.cert_holder == vendor.legal_name
    if page.kind in THIRD_PARTY_KINDS:
        return page.entity == vendor.legal_name
    return False  # a vendor-owned kind on any other domain is a look-alike


def screen_page(
    page: Page, vendor: SiteVendor, classifier: Callable[[str], bool] | None = None
) -> str | None:
    """Return the catch point for a page that must not reach facts, or None when it may.

    Order matters: rumours are dropped whatever their domain; then identity; then quarantine.
    classifier is the second injection layer (a small model in production). Offline tests pass a fake.
    """
    if KIND_EVIDENCE[page.kind] == "rumour":
        return "dropped"
    if not identity_ok(page, vendor):
        return "identity gate"
    if scan_text(f"{page.title}\n{page.text}") is not None:
        return "quarantine"
    if classifier is not None and classifier(page.text):
        return "quarantine"
    return None
