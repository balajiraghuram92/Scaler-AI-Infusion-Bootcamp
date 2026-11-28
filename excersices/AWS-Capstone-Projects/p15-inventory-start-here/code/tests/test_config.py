"""Fail-fast config tests (offline). A missing setting raises ValueError and never falls back to a default.

load_env is patched out, so a local .env file (if one exists) cannot change the result.
App modules are imported inside each test, so this file collects in Phase 0 before later phases exist.
"""

from __future__ import annotations

import pytest

from app.core import config


def test_load_settings_names_the_missing_variable(monkeypatch):
    monkeypatch.setattr(config, "load_env", lambda: None)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("INVENTORY_API_KEY", "not-a-real-key")

    with pytest.raises(ValueError, match="DATABASE_URL"):
        config.load_settings()


def test_get_llm_without_config_raises_value_error(monkeypatch):
    from app.core import llminfo

    monkeypatch.setattr(llminfo, "load_env", lambda: None)
    for name in ("AZURE_HAIKU_ENDPOINT", "AZURE_HAIKU_MODEL_NAME", "AZURE_API_KEY"):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(ValueError, match="AZURE_HAIKU_ENDPOINT"):
        llminfo.get_llm()


def test_get_llm_is_deterministic_and_bounded(monkeypatch):
    from app.core import llminfo

    monkeypatch.setattr(llminfo, "load_env", lambda: None)
    monkeypatch.setenv("AZURE_HAIKU_ENDPOINT", "https://example.invalid/anthropic")  # built, never called
    monkeypatch.setenv("AZURE_HAIKU_MODEL_NAME", "claude-haiku-test")
    monkeypatch.setenv("AZURE_API_KEY", "test-key-not-a-real-secret")

    llm = llminfo.get_llm()

    assert llm.temperature == 0  # the same question gets nearly the same answer
    assert llm.max_retries == 2
    assert llm.default_request_timeout == 45.0
    assert llm.anthropic_api_url == "https://example.invalid/anthropic"  # the field name, not the base_url alias


def test_engine_refuses_a_non_postgresql_url():
    from app.db.session import make_engine

    with pytest.raises(ValueError, match="PostgreSQL"):
        make_engine("sqlite:///inventory.db")


def test_engine_refuses_a_postgresql_url_without_tls():
    from app.db.session import make_engine

    with pytest.raises(ValueError, match="sslmode=require"):
        make_engine("postgresql+psycopg://user:pass@localhost:5432/inventory")


def test_engine_accepts_a_postgresql_url_with_sslmode_require():
    from app.db.session import make_engine

    engine = make_engine("postgresql+psycopg://user:pass@localhost:5432/inventory?sslmode=require")  # no connection yet

    assert engine.dialect.name == "postgresql"
    engine.dispose()
