"""Tavily adapter: result parsing is offline; the adapter refuses to start without its key."""
from datetime import date

import pytest

from app.tools.search import TavilySearchTool, parse_date, parse_results


def test_parse_results_maps_fields_and_skips_unusable_rows():
    payload = {
        "results": [
            {"url": "https://ledgerbrief.test/a", "title": "A", "content": "Text 9%", "published_date": "2026-10-14"},
            {"url": "", "content": "no url"},
            {"url": "https://markettape.test/b", "content": "", "published_date": "2026-10-15"},
            {"url": "https://oldwire.test/c", "content": "Undated text"},
        ]
    }

    hits = parse_results(payload)

    assert [hit.url for hit in hits] == ["https://ledgerbrief.test/a", "https://oldwire.test/c"]
    assert hits[0].published == date(2026, 10, 14)
    assert hits[1].published is None


def test_parse_date_accepts_rfc_2822_and_rejects_junk():
    assert parse_date("Wed, 14 Oct 2026 08:00:00 GMT") == date(2026, 10, 14)
    assert parse_date("2026-10-14T08:00:00Z") == date(2026, 10, 14)
    assert parse_date("sometime last week") is None


def test_tavily_tool_fails_fast_without_its_key(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    with pytest.raises(ValueError, match="TAVILY_API_KEY"):
        TavilySearchTool()
