"""Supersession: the newest dated claim with a different value supersedes older ones. The older claims are kept."""
from datetime import date

from app.checks.conflicts import resolve_conflicts
from app.schemas import Claim


def claim(
    source_id: str,
    value: str,
    published: date | None,
    *,
    freshness: str = "fresh",
    tier: int = 2,
    domain: str = "trade-desk.example.test",
) -> Claim:
    return Claim(
        check_id="c1",
        value=value,
        quote="a quote",
        url=f"https://{domain}/{source_id}",
        source_id=source_id,
        domain=domain,
        tier=tier,
        published=published,
        freshness=freshness,
    )


def test_newer_source_supersedes_older_and_the_older_claim_is_kept():
    old = claim("S1", "suspended", date(2025, 2, 10), freshness="stale", tier=3, domain="forum-chatter.example.invalid")
    new = claim("S2", "active", date(2026, 10, 3), tier=1, domain="regulator-register.example.test")
    resolved = {c.source_id: c for c in resolve_conflicts([old, new])}
    assert resolved["S1"].superseded_by == "S2"
    assert resolved["S2"].superseded_by is None
    assert len(resolved) == 2


def test_an_older_claim_with_the_same_value_is_not_superseded():
    older = claim("S1", "active", date(2026, 9, 1), tier=1, domain="regulator-register.example.test")
    newer = claim("S2", "active", date(2026, 10, 3))
    resolved = {c.source_id: c for c in resolve_conflicts([older, newer])}
    assert resolved["S1"].superseded_by is None


def test_a_disagreement_on_the_newest_date_supersedes_nothing():
    first = claim("S1", "1.5%", date(2026, 9, 2))
    second = claim("S2", "2.0%", date(2026, 9, 2), domain="ledger-blog.example.invalid")
    assert all(c.superseded_by is None for c in resolve_conflicts([first, second]))


def test_a_future_dated_claim_cannot_supersede_anything():
    current = claim("S1", "active", date(2026, 9, 1), tier=1, domain="regulator-register.example.test")
    future = claim("S2", "suspended", date(2027, 1, 1), freshness="future")
    resolved = {c.source_id: c for c in resolve_conflicts([current, future])}
    assert resolved["S1"].superseded_by is None
