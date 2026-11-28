"""P3. Source rules: registrable domains, the half-life freshness window (inclusive at two half-lives), copy-safe URLs,
and per-field half-lives from the config file."""
from datetime import date

import pytest

from app.config import DEFAULT_HALF_LIVES, DEFAULT_TRUST_CONFIG
from app.schemas import SearchHit
from app.sources.domains import load_trust_config, registrable_domain
from app.sources.freshness import claim_freshness, freshness_score, freshness_status, load_half_lives
from app.sources.urls import normalize_url, unique_hits
from tests.loaders import AS_OF, load_pages

SUFFIXES = frozenset({"co.uk", "co.in"})


def test_registrable_domains_keep_fictional_hosts_apart():
    assert registrable_domain("https://status.nimbuspay.example/uptime", SUFFIXES) == "nimbuspay.example"
    assert registrable_domain("https://registry.regulator.example/x", SUFFIXES) == "regulator.example"
    assert registrable_domain("https://www.shop.co.uk/x", SUFFIXES) == "shop.co.uk"


def test_every_fixture_page_domain_matches_its_url():
    trust = load_trust_config(DEFAULT_TRUST_CONFIG)
    for url, page in load_pages().items():
        assert page.domain == trust.domain_of(url), url


@pytest.mark.parametrize(
    ("published", "expected"),
    [
        (date(2026, 11, 27), "fresh"),
        (date(2024, 11, 27), "fresh"),  # exactly two half-lives (730 days) back: inside the window
        (date(2024, 11, 26), "stale"),
        (date(2026, 11, 28), "future"),
        (None, "undated"),
    ],
)
def test_freshness_window_is_two_half_lives_inclusive(published, expected):
    assert freshness_status(published, AS_OF, 365) == expected


def test_freshness_score_halves_each_half_life():
    assert freshness_score(0, 365) == 1.0
    assert freshness_score(365, 365) == 0.5
    assert freshness_score(730, 365) == 0.25


def test_future_and_undated_claims_have_no_score():
    assert claim_freshness(date(2026, 12, 1), AS_OF, 365) == ("future", 0.0)
    assert claim_freshness(None, AS_OF, 365) == ("undated", 0.0)


def test_per_field_half_lives_come_from_the_config():
    table, default = load_half_lives(DEFAULT_HALF_LIVES)
    assert freshness_status(date(2026, 8, 1), AS_OF, table["uptime"]) == "fresh"  # 118 days, window 180
    assert freshness_status(date(2026, 4, 1), AS_OF, table["uptime"]) == "stale"  # 240 days, window 180
    assert default == 365


def test_tracking_parameters_and_trailing_slash_are_ignored():
    assert normalize_url("https://Bizdaily.example/news/x/?utm_source=a&gclid=1") == "https://bizdaily.example/news/x"


def test_the_same_page_with_different_tracking_is_one_source():
    hits = [SearchHit(url="https://bizdaily.example/news/x?utm_medium=a"), SearchHit(url="https://bizdaily.example/news/x/")]
    assert len(unique_hits(hits)) == 1
