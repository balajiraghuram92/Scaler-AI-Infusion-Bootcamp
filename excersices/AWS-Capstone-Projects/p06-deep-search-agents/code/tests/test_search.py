"""P2. Search parsing keeps http(s) URLs and reads dates. The Tavily wrapper fails fast without its key."""
import pytest

from app.tools.search import TavilySearchTool, parse_results


def test_parse_results_keeps_only_http_urls_and_reads_the_dates():
    payload = {
        "results": [
            {"url": "ftp://files.example/x", "published_date": "2026-09-01"},
            {"url": "https://bizdaily.example/news/x", "title": "T", "published_date": "2026-09-01T10:00:00Z"},
            {"url": "https://bizdaily.example/news/y", "published_date": "not a date"},
        ]
    }
    hits = parse_results(payload)
    assert [h.url for h in hits] == ["https://bizdaily.example/news/x", "https://bizdaily.example/news/y"]
    assert hits[0].published.isoformat() == "2026-09-01"
    assert hits[1].published is None


def test_the_tavily_tool_raises_when_the_key_is_missing(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    with pytest.raises(ValueError):
        TavilySearchTool()
