"""P10. Value containment. The same fact written two ways is one value ('ananya rao' and 'ananya rao ceo since january 2026').
Different facts stay apart. Used by the conflict rules and the verdict rules."""
from datetime import date

import pytest

from app.checks.conflicts import resolve_conflicts
from app.checks.verdicts import compute_verdict
from app.schemas import CheckSpec, Claim
from app.text import cluster_values, same_value

CHECK = CheckSpec(id="c2", key="ceo", description="Who is the chief executive of NimbusPay?", asserted_value="Ananya Rao")


def _claim(source_id: str, value: str, *, tier: int, domain: str, published: date = date(2026, 1, 8)) -> Claim:
    return Claim(
        check_id="c2",
        value=value,
        quote="a quote",
        url=f"https://{domain}/{source_id}",
        source_id=source_id,
        domain=domain,
        origin=domain,
        tier=tier,
        published=published,
        freshness="fresh",
    )


@pytest.mark.parametrize("a, b", [
    ("ananya rao", "Ananya Rao CEO since January 2026"),
    ("1.5%", "1.5%"),
    ("Nimbus Pay Ltd", "nimbus pay ltd"),
])
def test_equal_or_contained_values_are_the_same_fact(a, b):
    assert same_value(a, b)


@pytest.mark.parametrize("a, b", [
    ("series a", "series b"),
    ("advisor", "founder"),
    ("1.5%", "2.0%"),
    ("ananya", "ananya rao"),
])
def test_different_facts_stay_apart(a, b):
    assert not same_value(a, b)


def test_the_representative_is_the_shortest_member_whatever_the_order():
    values = ["ananya rao ceo since january 2026", "ananya rao", "rohit mehra"]
    assert cluster_values(values) == cluster_values(list(reversed(values))) == ["ananya rao", "rohit mehra"]


def test_a_contained_value_from_a_second_source_is_not_a_conflict():
    verdict = compute_verdict(CHECK, [
        _claim("S1", "ananya rao", tier=1, domain="nimbuspay.example"),
        _claim("S2", "ananya rao ceo since january 2026", tier=2, domain="bizdaily.example"),
    ])
    assert verdict.verdict == "verified"
    assert verdict.conflicting == []


def test_two_different_people_are_still_unknown():
    verdict = compute_verdict(CHECK, [
        _claim("S1", "ananya rao", tier=1, domain="nimbuspay.example"),
        _claim("S2", "rohit mehra", tier=2, domain="bizdaily.example"),
    ])
    assert verdict.verdict == "unknown"


def test_an_older_claim_with_a_contained_value_is_not_superseded():
    older = _claim("S1", "ananya rao", tier=2, domain="bizdaily.example", published=date(2026, 1, 8))
    newer = _claim("S2", "ananya rao ceo since january 2026", tier=1, domain="nimbuspay.example", published=date(2026, 6, 1))
    resolved = {c.source_id: c for c in resolve_conflicts([older, newer])}
    assert resolved["S1"].superseded_by is None
