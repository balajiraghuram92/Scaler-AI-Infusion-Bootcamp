"""The model factory fails fast when its Azure settings are missing."""
import pytest

from app.core.llminfo import get_llm


def test_missing_settings_raise_value_error(monkeypatch):
    for name in ("AZURE_HAIKU_ENDPOINT", "AZURE_API_KEY", "AZURE_HAIKU_MODEL_NAME"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="AZURE_HAIKU_ENDPOINT"):
        get_llm()
