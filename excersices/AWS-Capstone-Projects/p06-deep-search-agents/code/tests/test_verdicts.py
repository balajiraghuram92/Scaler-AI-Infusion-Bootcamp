"""Verdicts: computed in code from tiers, dates and corroboration. The fixture must match the hand labels."""
import asyncio
from datetime import date

from app.checks.verdicts import compute_verdict
from app.run import run_research
from app.schemas import CheckSpec, Claim
from tests.fakes import make_deps

CHECK = CheckSpec(id="c1", key="fee_rate", description="What is the fee charged by Cobalt Remit Ltd?", asserted_value="1.5%")
REGULATOR = "regulator-register.example.test"
TRADE_DESK = "trade-desk.example.test"
LEDGER = "ledger-blog.example.invalid"
FORUM = "forum-chatter.example.invalid"


def claim(
    source_id: str,
    value: str,
    *,
    tier: int,
    domain: str,
    published: date | None = date(2026, 9, 1),
    freshness: str = "fresh",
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


def test_fixture_verdicts_match_the_hand_labels(brief, expected):
    result = asyncio.run(run_research(brief, make_deps()))
    assert {v.check_id: v.verdict for v in result.verdicts} == expected


def test_the_fee_verdict_lists_conflicting_and_superseded_sources(brief):
    result = asyncio.run(run_research(brief, make_deps()))
    urls = {s.source_id: s.url for s in result.sources}
    fee = next(v for v in result.verdicts if v.check_id == "c3")
    assert {urls[i] for i in fee.conflicting} == {
        "https://trade-desk.example.test/news/cobalt-remit-fee-change",
        "https://ledger-blog.example.invalid/notes/cobalt-remit-fees-september",
    }
    assert {urls[i] for i in fee.superseded} == {"https://payments-watch.example.test/reviews/fee-table-january-2026"}


def test_the_licence_verdict_keeps_the_stale_suspension_as_superseded(brief):
    result = asyncio.run(run_research(brief, make_deps()))
    urls = {s.source_id: s.url for s in result.sources}
    licence = next(v for v in result.verdicts if v.check_id == "c1")
    assert {urls[i] for i in licence.supporting} == {
        "https://regulator-register.example.test/registers/cobalt-remit-ltd",
        "https://trade-desk.example.test/news/cobalt-remit-trading-update",
    }
    assert {urls[i] for i in licence.superseded} == {"https://forum-chatter.example.invalid/threads/cobalt-remit-licence-2025"}


def test_the_chief_executive_verdict_is_unknown_and_the_older_name_is_kept(brief):
    result = asyncio.run(run_research(brief, make_deps()))
    urls = {s.source_id: s.url for s in result.sources}
    ceo = next(v for v in result.verdicts if v.check_id == "c4")
    assert ceo.verdict == "unknown"
    assert ceo.current_value == "dorian vance"
    assert {urls[i] for i in ceo.superseded} == {"https://regulator-register.example.test/registers/cobalt-remit-ltd"}


def test_one_tier_3_domain_cannot_verify_or_contradict():
    verdict = compute_verdict(CHECK, [claim("S1", "1.5%", tier=3, domain=FORUM)])
    assert verdict.verdict == "unknown"
    assert verdict.current_value == "1.5%"


def test_a_tier_1_source_alone_is_enough_to_verify():
    verdict = compute_verdict(CHECK, [claim("S1", "1.5%", tier=1, domain=REGULATOR)])
    assert verdict.verdict == "verified"
    assert verdict.supporting == ["S1"]


def test_two_tier_2_domains_contradict_the_asserted_value():
    verdict = compute_verdict(
        CHECK,
        [claim("S1", "2.0%", tier=2, domain=TRADE_DESK), claim("S2", "2.0%", tier=2, domain=LEDGER)],
    )
    assert verdict.verdict == "contradicted"
    assert verdict.conflicting == ["S1", "S2"]
    assert verdict.supporting == []


def test_stale_only_evidence_is_unknown():
    stale = claim("S1", "1.5%", tier=1, domain=REGULATOR, published=date(2025, 2, 10), freshness="stale")
    verdict = compute_verdict(CHECK, [stale])
    assert verdict.verdict == "unknown"
    assert "no fresh" in verdict.reason


def test_a_same_day_disagreement_is_unknown_with_both_sources_listed():
    verdict = compute_verdict(
        CHECK,
        [claim("S1", "1.5%", tier=2, domain=TRADE_DESK), claim("S2", "2.0%", tier=2, domain=LEDGER)],
    )
    assert verdict.verdict == "unknown"
    assert verdict.conflicting == ["S1", "S2"]
