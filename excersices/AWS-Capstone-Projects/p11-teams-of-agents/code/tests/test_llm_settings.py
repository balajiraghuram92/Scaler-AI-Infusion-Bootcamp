"""Phase 0: missing LLM settings fail fast. Imports only Phase 0 modules, so this file collects on its own."""

import pytest

from app.core.llminfo import get_llm


def test_missing_llm_settings_fail_fast(monkeypatch):
    for name in ("AZURE_HAIKU_ENDPOINT", "AZURE_HAIKU_MODEL_NAME", "AZURE_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="LLM settings missing"):
        get_llm()
