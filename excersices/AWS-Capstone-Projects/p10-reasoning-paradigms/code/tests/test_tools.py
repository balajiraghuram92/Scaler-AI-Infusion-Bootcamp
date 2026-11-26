"""Tool arithmetic and lookups over the fixture. Surprise maths is Python Decimal, never model output."""

import json
from decimal import Decimal

import pytest

from app.tools.desk_tools import TOOLS, lookup_company, surprise_decimal, surprise_pct

EXPECTED_SURPRISE = {
    "QBRX": "8.00",
    "ZHLF": "5.00",
    "TQNL": "-2.00",
    "MRDK": "-2.00",
    "KSTQ": "-8.00",
}


def test_surprise_pct_matches_hand_maths(task) -> None:
    for company_id, expected in EXPECTED_SURPRISE.items():
        assert surprise_pct(company_id, task.companies) == expected


def test_unknown_company_is_refused(task) -> None:
    with pytest.raises(ValueError, match="unknown company_id"):
        surprise_pct("NOPE", task.companies)


def test_zero_consensus_is_refused(task) -> None:
    company = task.companies[0].model_copy(update={"eps_consensus": Decimal("0")})
    with pytest.raises(ValueError, match="undefined"):
        surprise_decimal(company)


def test_lookup_returns_facts_as_json(task) -> None:
    data = json.loads(lookup_company("ZHLF", task.companies))
    assert data["guidance"] == "raised"
    assert data["eps_actual"] == "1.26"


def test_tool_registry_has_the_two_tools() -> None:
    assert set(TOOLS) == {"lookup_company", "surprise_pct"}
