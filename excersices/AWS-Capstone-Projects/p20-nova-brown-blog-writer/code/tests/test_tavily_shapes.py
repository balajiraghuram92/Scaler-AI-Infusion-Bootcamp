"""Tavily reply shapes and dates. Needs langchain-tavily installed (Phase 6). Offline: no call is made. Phase 6 tests."""

from __future__ import annotations

from datetime import date

import pytest

from app.search.tavily import extract_results, to_hit


def test_tavily_result_shapes_are_accepted_and_others_rejected():
    items = [{"url": "https://gov-stats.example/a"}]
    assert extract_results({"results": items}) == items
    assert extract_results(items) == items
    assert extract_results('{"results": []}') == []
    with pytest.raises(ValueError, match="Unexpected Tavily result shape"):
        extract_results(42)


def test_dated_item_becomes_a_hit_with_a_date():
    hit = to_hit({"url": "https://gov-stats.example/d", "published_date": "2026-11-10", "content": "x"})
    assert hit.published == date(2026, 11, 10)
    assert hit.snippet == "x"


@pytest.mark.parametrize("item", [{"url": "https://gov-stats.example/no-key"}, {"url": "u", "published_date": ""}])
def test_missing_or_empty_date_becomes_none(item):
    # The trusted filter then drops the hit with reason "no published date" (DESIGN open question 6).
    assert to_hit(item).published is None
