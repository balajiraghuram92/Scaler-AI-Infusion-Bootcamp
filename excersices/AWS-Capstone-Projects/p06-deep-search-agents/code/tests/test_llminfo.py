"""Settings fail fast: missing model settings and a missing Tavily key raise ValueError. Search results parse with rules."""
import pytest

from app.core.llminfo import get_llm
from app.tools.search import TavilySearchTool, parse_results


def test_get_llm_raises_when_the_model_settings_are_missing(monkeypatch):
    for name in ("AZURE_HAIKU_ENDPOINT", "AZURE_API_KEY", "AZURE_HAIKU_MODEL_NAME"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError):
        get_llm()


def test_the_tavily_tool_raises_when_the_key_is_missing(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    with pytest.raises(ValueError):
        TavilySearchTool()


def test_parse_results_keeps_only_http_urls_and_reads_the_dates():
    payload = {
        "results": [
            {"url": "ftp://files.example.test/x", "published_date": "2026-09-01"},
            {"url": "https://trade-desk.example.test/news/x", "title": "T", "published_date": "2026-09-01T10:00:00Z"},
            {"url": "https://trade-desk.example.test/news/y", "published_date": "not a date"},
        ]
    }
    hits = parse_results(payload)
    assert [h.url for h in hits] == [
        "https://trade-desk.example.test/news/x",
        "https://trade-desk.example.test/news/y",
    ]
    assert hits[0].published.isoformat() == "2026-09-01"
    assert hits[1].published is None
