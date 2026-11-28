"""P0. Settings fail fast: missing model settings raise ValueError, and the error never prints a value."""
import pytest

from app.core.llminfo import get_llm


def test_get_llm_raises_when_the_model_settings_are_missing(monkeypatch):
    for name in ("AZURE_HAIKU_ENDPOINT", "AZURE_API_KEY", "AZURE_HAIKU_MODEL_NAME"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError) as caught:
        get_llm()
    assert "AZURE_API_KEY" in str(caught.value)
