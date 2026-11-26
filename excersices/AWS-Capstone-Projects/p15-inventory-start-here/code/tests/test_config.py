"""Fail-fast config tests (offline). A missing setting raises ValueError and never falls back to a default.

load_env is patched out, so a local .env file (if one exists) cannot change the result.
"""

from __future__ import annotations

import pytest

from app.core import config, llminfo
from app.db.session import make_engine


def test_load_settings_names_the_missing_variable(monkeypatch):
    monkeypatch.setattr(config, "load_env", lambda: None)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("INVENTORY_API_KEY", "not-a-real-key")

    with pytest.raises(ValueError, match="DATABASE_URL"):
        config.load_settings()


def test_get_llm_without_config_raises_value_error(monkeypatch):
    monkeypatch.setattr(llminfo, "load_env", lambda: None)
    for name in ("AZURE_HAIKU_ENDPOINT", "AZURE_HAIKU_MODEL_NAME", "AZURE_API_KEY"):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(ValueError, match="AZURE_HAIKU_ENDPOINT"):
        llminfo.get_llm()


def test_engine_refuses_a_non_postgresql_url():
    with pytest.raises(ValueError, match="PostgreSQL"):
        make_engine("sqlite:///inventory.db")
