"""Source rules: registrable domains, freshness boundaries, URL de-duplication, and trust tiers read from the config file."""
import json
from datetime import date

import pytest

from app.config import DEFAULT_TRUST_CONFIG
from app.schemas import SearchHit
from app.sources.domains import load_trust_config, registrable_domain
from app.sources.freshness import freshness_status
from app.sources.urls import normalize_url, unique_hits
from tests.fake_web import load_pages

SUFFIXES = frozenset({"example.test", "example.invalid", "co.uk"})
AS_OF = date(2026, 11, 26)


def test_fictional_domains_are_kept_apart():
    assert registrable_domain("https://news.trade-desk.example.test/a", SUFFIXES) == "trade-desk.example.test"
    assert registrable_domain("https://www.regulator-register.example.test/x", SUFFIXES) == "regulator-register.example.test"
    assert registrable_domain("https://ledger-blog.example.invalid/notes", SUFFIXES) == "ledger-blog.example.invalid"
    assert registrable_domain("https://www.shop.co.uk/x", SUFFIXES) == "shop.co.uk"


def test_without_a_listed_suffix_the_last_two_labels_are_used():
    assert registrable_domain("https://a.b.example.org/x", SUFFIXES) == "example.org"


def test_every_fixture_page_domain_matches_its_url():
    trust = load_trust_config(DEFAULT_TRUST_CONFIG)
    for url, page in load_pages().items():
        assert page.domain == trust.domain_of(url), url


def test_tiers_come_from_the_config_and_unknown_domains_get_the_default():
    trust = load_trust_config(DEFAULT_TRUST_CONFIG)
    assert trust.tier_of("regulator-register.example.test") == 1
    assert trust.tier_of("trade-desk.example.test") == 2
    assert trust.tier_of("forum-chatter.example.invalid") == 3
    assert trust.tier_of("unlisted.example.test") == trust.default_tier == 3


@pytest.mark.parametrize(
    ("published", "expected"),
    [
        (date(2026, 11, 26), "fresh"),
        (date(2025, 11, 26), "fresh"),  # exactly 365 days back: inside the window
        (date(2025, 11, 25), "stale"),
        (date(2026, 11, 27), "future"),
        (None, "undated"),
    ],
)
def test_freshness_window_boundaries(published, expected):
    assert freshness_status(published, AS_OF, 365) == expected


def test_tracking_parameters_and_trailing_slash_are_ignored():
    assert normalize_url("https://Trade-Desk.example.test/news/x/?utm_source=a&gclid=1") == (
        "https://trade-desk.example.test/news/x"
    )


def test_the_same_page_with_different_tracking_is_one_source():
    hits = [
        SearchHit(url="https://trade-desk.example.test/news/x?utm_medium=a"),
        SearchHit(url="https://trade-desk.example.test/news/x/"),
    ]
    assert len(unique_hits(hits)) == 1


def test_config_rejects_a_domain_listed_in_two_tiers(tmp_path):
    path = tmp_path / "tiers.json"
    path.write_text(json.dumps({"tiers": {"1": ["a.example.test"], "2": ["a.example.test"]}}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_trust_config(path)


def test_config_rejects_an_unknown_tier(tmp_path):
    path = tmp_path / "tiers.json"
    path.write_text(json.dumps({"tiers": {"4": ["a.example.test"]}}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_trust_config(path)
