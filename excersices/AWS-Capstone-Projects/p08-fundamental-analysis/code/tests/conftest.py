"""Shared fixtures: the fictional company and the scripted LLM replies. No network, no .env."""

import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def no_backoff_sleep(monkeypatch) -> None:
    """Retries wait 1 s, then 2 s, in live runs. Tests set the base to zero so the suite does not sleep."""
    monkeypatch.setattr("app.retry.BACKOFF_BASE_SECONDS", 0.0)


@pytest.fixture
def company_payload() -> dict:
    return json.loads((FIXTURES / "kestrel_financials.json").read_text(encoding="utf-8"))


@pytest.fixture
def scripted_replies() -> dict[str, str]:
    raw = json.loads((FIXTURES / "scripted_replies.json").read_text(encoding="utf-8"))
    return {role: json.dumps(reply) for role, reply in raw.items()}
