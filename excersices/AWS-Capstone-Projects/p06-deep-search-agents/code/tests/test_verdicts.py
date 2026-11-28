"""P5. Verdict rules, with fixed claims: tier rules, origin counting, the unknown reasons, and the noisy-OR confidence."""
from datetime import date

from app.checks.verdicts import compute_verdict, noisy_or
from app.schemas import CheckSpec, Claim

CHECK = CheckSpec(id="c1", key="fee_rate", description="What is the fee charged by NimbusPay?", asserted_value="1.5%")
REGULATOR = "regulator.example"
BIZDAILY = "bizdaily.example"
PAYMENTS = "payments-watch.example"
FORUM = "forum-chatter.example"


def claim(source_id: str, value: str, *, tier: int, domain: str, origin: str = "", published: date = date(2026, 9, 1), freshness: str = "fresh") -> Claim:
    return Claim(
        check_id="c1",
        value=value,
        quote="a quote",
        url=f"https://{domain}/{source_id}",
        source_id=source_id,
        domain=domain,
        origin=origin or domain,
        tier=tier,
        published=published,
        freshness=freshness,
    )


def test_one_tier_3_domain_cannot_verify():
    verdict = compute_verdict(CHECK, [claim("S1", "1.5%", tier=3, domain=FORUM)])
    assert verdict.verdict == "unknown"
    assert verdict.current_value == "1.5%"


def test_a_tier_1_source_alone_is_enough_to_verify():
    verdict = compute_verdict(CHECK, [claim("S1", "1.5%", tier=1, domain=REGULATOR)])
    assert verdict.verdict == "verified"
    assert verdict.supporting == ["S1"]


def test_two_tier_2_origins_contradict_the_asserted_value():
    verdict = compute_verdict(CHECK, [claim("S1", "2.0%", tier=2, domain=BIZDAILY), claim("S2", "2.0%", tier=2, domain=PAYMENTS)])
    assert verdict.verdict == "contradicted"
    assert verdict.conflicting == ["S1", "S2"]


def test_two_copies_of_one_origin_are_not_corroboration():
    copies = [
        claim("S1", "2.0%", tier=2, domain=BIZDAILY),
        claim("S2", "2.0%", tier=2, domain=PAYMENTS, origin=BIZDAILY),
    ]
    verdict = compute_verdict(CHECK, copies)
    assert verdict.verdict == "unknown"
    assert "one origin" in verdict.reason


def test_stale_only_evidence_is_unknown():
    verdict = compute_verdict(CHECK, [claim("S1", "1.5%", tier=1, domain=REGULATOR, freshness="stale")])
    assert verdict.verdict == "unknown"
    assert "no fresh" in verdict.reason


def test_values_that_disagree_within_the_window_are_unknown_with_both_listed():
    verdict = compute_verdict(CHECK, [claim("S1", "1.5%", tier=2, domain=BIZDAILY), claim("S2", "2.0%", tier=2, domain=PAYMENTS)])
    assert verdict.verdict == "unknown"
    assert verdict.conflicting == ["S1", "S2"]


def test_noisy_or_counts_each_origin_once():
    regulator = claim("S1", "x", tier=1, domain=REGULATOR)
    official = claim("S2", "x", tier=2, domain="nimbuspay.example")
    assert noisy_or([regulator]) == 0.85
    assert noisy_or([regulator, official]) == round(1 - 0.15 * 0.3, 3)
    assert noisy_or([regulator, regulator]) == 0.85
