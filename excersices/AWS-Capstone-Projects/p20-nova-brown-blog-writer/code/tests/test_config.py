"""Fail-fast config, profile loading, JSON reply parsing. All offline. Phase 0 tests."""

from __future__ import annotations

import pytest

from app.config import load_profiles, load_settings, profiles_block
from app.core.llminfo import get_llm, parse_json_model
from app.core.schemas import Review
from tests.fakes import FIXTURES


def test_empty_allowlist_fails_fast(monkeypatch):
    monkeypatch.setenv("TRUSTED_DOMAINS", "")
    with pytest.raises(ValueError, match="TRUSTED_DOMAINS"):
        load_settings()


def test_max_edits_outside_one_to_five_fails_fast(monkeypatch):
    monkeypatch.setenv("TRUSTED_DOMAINS", "trusted-labs.example")
    monkeypatch.setenv("MAX_EDITS", "9")
    with pytest.raises(ValueError, match="MAX_EDITS"):
        load_settings()


def test_missing_azure_key_fails_fast(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.invalid/")
    monkeypatch.setenv("AZURE_OPENAI_CHAT_DEPLOYMENT", "chat-deployment")
    monkeypatch.setenv("AZURE_API_KEY", "")
    with pytest.raises(ValueError, match="AZURE_API_KEY"):
        get_llm()


def test_missing_planner_deployment_fails_fast(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.invalid/")
    monkeypatch.setenv("AZURE_API_KEY", "not-a-real-key")
    monkeypatch.setenv("AZURE_OPENAI_PLANNER_DEPLOYMENT", "")
    with pytest.raises(ValueError, match="AZURE_OPENAI_PLANNER_DEPLOYMENT"):
        get_llm(deployment_var="AZURE_OPENAI_PLANNER_DEPLOYMENT")


def test_missing_profiles_fail_fast():
    with pytest.raises(ValueError, match="not found"):
        load_profiles("does/not/exist")


def test_six_profiles_load_and_wrap_in_named_tags():
    profiles = load_profiles(str(FIXTURES / "profiles"))
    # The fixture folder also has the optional style_guide.md (27 Nov pass), which loads as a seventh profile.
    assert list(profiles) == ["character", "article", "structure", "mechanics", "terminology", "tonality", "style_guide"]
    assert '<profile name="character">' in profiles_block(profiles)


def test_bad_json_reply_raises_value_error():
    with pytest.raises(ValueError, match="Review"):
        parse_json_model("I think it is fine.", Review)


def test_fenced_json_reply_is_accepted():
    reply = '```json\n{"reviews": []}\n```'
    assert parse_json_model(reply, Review).passed is True
