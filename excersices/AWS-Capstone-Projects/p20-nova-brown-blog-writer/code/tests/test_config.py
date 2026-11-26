"""Fail-fast config, JSON reply parsing, search reply shapes. All offline."""

from __future__ import annotations

import pytest

from app.config import load_settings, load_style_guide
from app.core.llminfo import get_llm, parse_json_model
from app.core.schemas import Review
from app.search.tavily import extract_results


def test_empty_allowlist_fails_fast(monkeypatch):
    monkeypatch.setenv("TRUSTED_DOMAINS", "")
    with pytest.raises(ValueError, match="TRUSTED_DOMAINS"):
        load_settings()


def test_missing_azure_key_fails_fast(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.invalid/")
    monkeypatch.setenv("AZURE_OPENAI_CHAT_DEPLOYMENT", "chat-deployment")
    monkeypatch.setenv("AZURE_API_KEY", "")
    with pytest.raises(ValueError, match="AZURE_API_KEY"):
        get_llm()


def test_missing_style_guide_fails_fast():
    with pytest.raises(ValueError, match="not found"):
        load_style_guide("does/not/exist.md")


def test_bad_json_reply_raises_value_error():
    with pytest.raises(ValueError, match="Review"):
        parse_json_model("I think it is fine.", Review)


def test_fenced_json_reply_is_accepted():
    reply = '```json\n{"passed": true, "issues": []}\n```'
    assert parse_json_model(reply, Review).passed is True


def test_tavily_result_shapes_are_accepted_and_others_rejected():
    items = [{"url": "https://gov-stats.example/a"}]
    assert extract_results({"results": items}) == items
    assert extract_results(items) == items
    assert extract_results('{"results": []}') == []
    with pytest.raises(ValueError, match="Unexpected Tavily result shape"):
        extract_results(42)
