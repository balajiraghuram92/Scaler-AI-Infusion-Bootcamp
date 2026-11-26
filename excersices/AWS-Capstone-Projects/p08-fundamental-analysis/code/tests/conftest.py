"""Shared fixtures: the fictional company and the scripted LLM replies. No network, no .env."""

import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def company_payload() -> dict:
    return json.loads((FIXTURES / "kestrel_financials.json").read_text(encoding="utf-8"))


@pytest.fixture
def scripted_replies() -> dict[str, str]:
    raw = json.loads((FIXTURES / "scripted_replies.json").read_text(encoding="utf-8"))
    return {role: json.dumps(reply) for role, reply in raw.items()}
