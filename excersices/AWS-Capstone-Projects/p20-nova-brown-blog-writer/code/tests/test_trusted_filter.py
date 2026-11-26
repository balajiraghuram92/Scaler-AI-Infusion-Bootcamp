"""Trusted-source filter: allowlist (exact, subdomain, lookalike) and freshness (boundary, undated, future)."""

from __future__ import annotations

from datetime import timedelta

from app.core.schemas import SearchHit
from app.search.tavily import extract_results, to_hit
from app.tools.trusted import filter_trusted, host_allowed
from tests.fakes import ALLOWLIST, TODAY, load_hits


def test_keeps_only_allowlisted_fresh_dated_hits():
    result = filter_trusted(load_hits(), ALLOWLIST, max_age_days=365, today=TODAY)

    kept_urls = [hit.url for hit in result.kept]
    assert kept_urls == [
        "https://www.trusted-labs.example/reports/basin-rainfall-2026",
        "https://gov-stats.example/tables/rainfall-2026",
    ]
    reasons = {drop.url: drop.reason for drop in result.dropped}
    assert reasons["https://trusted-labs.example/archive/basin-2019"] == "outside freshness window"
    assert reasons["https://evil-trusted-labs.example/basin-rainfall"] == "domain not on allowlist"
    assert reasons["https://gov-stats.example/data/rainfall-undated"] == "no published date"
    assert reasons["https://blog.unknown.example/basin-post"] == "domain not on allowlist"
    assert reasons["https://trusted-labs.example/notes/future-outlook"] == "outside freshness window"


def test_subdomain_passes_but_lookalike_domains_do_not():
    assert host_allowed("https://www.trusted-labs.example/x", ALLOWLIST)
    assert host_allowed("https://trusted-labs.example/x", ALLOWLIST)
    assert not host_allowed("https://evil-trusted-labs.example/x", ALLOWLIST)
    assert not host_allowed("https://trusted-labs.example.evil.test/x", ALLOWLIST)
    assert not host_allowed("not a url", ALLOWLIST)


def test_freshness_boundary_is_inclusive_at_max_age():
    on_boundary = SearchHit(
        url="https://gov-stats.example/a", published=TODAY - timedelta(days=365)
    )
    one_day_too_old = SearchHit(
        url="https://gov-stats.example/b", published=TODAY - timedelta(days=366)
    )
    result = filter_trusted([on_boundary, one_day_too_old], ALLOWLIST, max_age_days=365, today=TODAY)

    assert [hit.url for hit in result.kept] == ["https://gov-stats.example/a"]
    assert result.dropped[0].url == "https://gov-stats.example/b"


def test_undated_tavily_item_is_dropped_by_the_filter():
    # Tavily's basic results may leave out published_date, or send "" (DESIGN open question 6).
    # to_hit maps both to published=None, and filter_trusted drops them with a reason.
    items = [
        {"url": "https://gov-stats.example/data/no-key", "title": "No date key", "content": "x"},
        {"url": "https://gov-stats.example/data/empty-date", "published_date": ""},
        {"url": "https://gov-stats.example/data/dated", "published_date": "2026-11-10"},
    ]
    hits = [to_hit(item) for item in extract_results(items)]

    result = filter_trusted(hits, ALLOWLIST, max_age_days=365, today=TODAY)

    assert [hit.url for hit in result.kept] == ["https://gov-stats.example/data/dated"]
    assert {drop.url: drop.reason for drop in result.dropped} == {
        "https://gov-stats.example/data/no-key": "no published date",
        "https://gov-stats.example/data/empty-date": "no published date",
    }
