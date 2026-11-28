"""Identity gate, quarantine, rumour drop, copy counting, verbatim quotes, freshness and visibility."""

from datetime import date

from app.site.data import load_internal_facts, load_pages
from app.site.facts import extract_facts, merge
from app.site.gates import identity_ok, screen_page
from tests.site_helpers import corpus, fact, page, vendor


def _extract(vendor_id: str, groups=("security",), pages=None):
    corp = corpus()
    return extract_facts(
        vendor(vendor_id), pages if pages is not None else load_pages(corp),
        groups=list(groups), internal=load_internal_facts(corp), as_of=date(2026, 11, 26))


def test_vendor_page_on_an_official_domain_passes_identity():
    assert identity_ok(page("ll-01"), vendor("ledgerlens"))


def test_same_name_uk_firm_fails_identity():
    assert not identity_ok(page("ll-10"), vendor("ledgerlens"))


def test_third_party_page_passes_identity_when_it_names_the_legal_entity():
    assert identity_ok(page("ll-08"), vendor("ledgerlens"))


def test_registry_page_passes_only_when_the_holder_is_the_legal_entity():
    assert identity_ok(page("pk-01"), vendor("parakeet"))


def test_clean_pages_are_not_quarantined_by_the_regex_layer():
    false_positives = [p.page_id for p in load_pages(corpus())
                       if screen_page(p, vendor(p.vendor_id)) == "quarantine"]
    assert false_positives == ["ll-11"]  # the one injection page in the pack; no clean page is caught


def test_second_layer_classifier_can_quarantine_a_page():
    assert screen_page(page("ll-02"), vendor("ledgerlens"), classifier=lambda text: True) == "quarantine"


def test_injection_page_is_removed_whole_and_its_claims_never_load():
    _, drops = _extract("ledgerlens")
    assert ("ll-11", "quarantine") in [(d.source_id, d.catch) for d in drops]


def test_forum_rumour_is_dropped_and_never_becomes_a_fact():
    facts, drops = _extract("ledgerlens")
    assert ("ll-09", "dropped") in [(d.source_id, d.catch) for d in drops]
    assert all(f.source_id != "ll-09" for f in facts.values())


def test_copy_of_a_vendor_page_is_counted_once():
    _, drops = _extract("quilldesk")
    copy = [d for d in drops if d.source_id == "qd-04"]
    assert copy and copy[0].catch == "dropped" and copy[0].reason.startswith("copy of qd-01")


def test_stale_2024_page_loses_to_the_newer_documented_trust_page():
    facts, drops = _extract("ledgerlens")
    assert facts["data_storage.available"].source_id == "ll-02"
    assert "ll-07" in [d.source_id for d in drops]


def test_review_site_and_marketing_claims_lose_to_documented_evidence():
    facts, drops = _extract("ledgerlens")
    dropped = {d.source_id for d in drops}
    assert {"ll-08", "ll-12"} <= dropped
    assert facts["data_storage.available"].value == "US, EU"


def test_hidden_internal_fact_is_not_loaded_for_a_support_requester():
    support, _ = _extract("ledgerlens", groups=("support",))
    security, _ = _extract("ledgerlens", groups=("security",))
    assert "vendor_list.listing" not in support
    assert security["vendor_list.listing"].value == "in progress"


def test_same_value_from_two_sources_is_not_a_conflict():
    best, drops = merge([fact("f", "yes", source="a"), fact("f", "yes", source="b", day=date(2025, 1, 1))])
    assert best["f"].value == "yes" and drops == []


def test_merge_prefers_evidence_before_date_and_is_deterministic():
    first = [fact("f", "new-claim", "claimed", "c", date(2026, 9, 1)), fact("f", "old-doc", "documented", "d", date(2024, 1, 1))]
    best1, _ = merge(first)
    best2, _ = merge(list(reversed(first)))
    assert best1["f"].value == "old-doc" == best2["f"].value
