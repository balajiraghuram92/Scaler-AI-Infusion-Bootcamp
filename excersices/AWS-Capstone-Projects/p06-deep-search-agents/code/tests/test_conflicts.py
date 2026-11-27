"""P5. Supersession: the newest dated claim wins. Older different values are superseded and kept. A different value within
30 days of the newest is an unresolved conflict, and nothing is superseded."""
from datetime import date

from app.checks.conflicts import resolve_conflicts
from app.schemas import Claim


def claim(source_id: str, value: str, published: date, *, freshness: str = "fresh", tier: int = 2, domain: str = "bizdaily.example") -> Claim:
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
    old = claim("S1", "in-principle approval", date(2024, 6, 10), freshness="stale", tier=3, domain="forum-chatter.example")
    new = claim("S2", "final authorisation", date(2025, 8, 14), tier=1, domain="regulator.example")
    resolved = {c.source_id: c for c in resolve_conflicts([old, new])}
    assert resolved["S1"].superseded_by == "S2"
    assert resolved["S2"].superseded_by is None
    assert len(resolved) == 2


def test_an_older_claim_with_the_same_value_is_not_superseded():
    older = claim("S1", "2.0%", date(2026, 4, 1))
    newer = claim("S2", "2.0%", date(2026, 5, 28))
    resolved = {c.source_id: c for c in resolve_conflicts([older, newer])}
    assert resolved["S1"].superseded_by is None


def test_a_different_value_within_30_days_is_unresolved():
    first = claim("S1", "99.95%", date(2026, 11, 1))
    second = claim("S2", "99.9%", date(2026, 10, 20), domain="forum-chatter.example", tier=3)  # 12 days earlier
    assert all(c.superseded_by is None for c in resolve_conflicts([first, second]))


def test_a_different_value_more_than_30_days_older_is_superseded():
    newer = claim("S1", "2.0%", date(2026, 5, 28))
    older = claim("S2", "1.5%", date(2026, 1, 15))  # more than 30 days before
    resolved = {c.source_id: c for c in resolve_conflicts([newer, older])}
    assert resolved["S2"].superseded_by == "S1"


def test_a_future_dated_claim_cannot_supersede_anything():
    current = claim("S1", "final authorisation", date(2026, 9, 1), tier=1, domain="regulator.example")
    future = claim("S2", "revoked", date(2027, 1, 1), freshness="future")
    resolved = {c.source_id: c for c in resolve_conflicts([current, future])}
    assert resolved["S1"].superseded_by is None
