"""Source checks: duplicate URLs and domains, and the freshness window."""
from datetime import timedelta

from app.checks.sources import admit, distinct_domains, domain_of, normalize_url, window_reason
from tests.fakes import AS_OF


def test_tracking_parameter_and_trailing_slash_do_not_make_a_new_url():
    assert normalize_url("https://ledgerbrief.test/harbourline-q3/?utm_source=x") == normalize_url(
        "https://ledgerbrief.test/harbourline-q3"
    )


def test_admit_drops_duplicates_stale_and_undated(search_hits):
    kept, dropped = admit(search_hits, AS_OF, max_age_days=180)

    assert {hit.url for hit in kept} == {
        "https://ledgerbrief.test/harbourline-q3",
        "https://markettape.test/news/harbourline-outlook",
        "https://ledgerbrief.test/interviews/harbourline-cfo",
    }
    assert dropped == {"duplicate_url": 1, "undated": 1, "future": 0, "stale": 1}


def test_same_domain_is_counted_once(search_hits):
    ledger = [hit for hit in search_hits if domain_of(hit.url) == "ledgerbrief.test"]
    assert len(ledger) == 3
    assert distinct_domains(ledger) == {"ledgerbrief.test"}


def test_domain_of_collapses_www_and_subdomains():
    assert domain_of("https://www.news.ledgerbrief.test/x") == "ledgerbrief.test"


def test_freshness_window_is_inclusive_at_both_ends():
    start = AS_OF - timedelta(days=180)
    assert window_reason(start, AS_OF, 180) is None
    assert window_reason(start - timedelta(days=1), AS_OF, 180) == "stale"
    assert window_reason(AS_OF, AS_OF, 180) is None
    assert window_reason(AS_OF + timedelta(days=1), AS_OF, 180) == "future"
    assert window_reason(None, AS_OF, 180) == "undated"


def test_fixture_domains_match_their_urls(raw_results):
    for row in raw_results:
        assert row["domain"] == domain_of(row["url"])
