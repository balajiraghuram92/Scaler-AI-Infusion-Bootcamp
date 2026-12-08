"""Ratio retriever: lookup by name and year, errors for unknown inputs, and a scripted tool call."""

from decimal import Decimal

import pytest

from bots.finance_agent.finance.fixtures_io import load_statements
from bots.finance_agent.finance.ratios import compute_all, to_state_form
from bots.finance_agent.finance.retriever import latest_year, lookup_ratio, make_ratio_tool, ratios_for_year
from tests.finance_agent.helpers import FIXTURES, tool_call_model


@pytest.fixture
def ratios() -> dict[str, dict[str, str]]:
    return to_state_form(compute_all(load_statements(FIXTURES)))


def test_lookup_by_name_and_year(ratios):
    assert lookup_ratio(ratios, "roe", "FY2025") == Decimal("0.1167")
    assert lookup_ratio(ratios, "current_ratio", "FY2024") == Decimal("1.5000")


def test_unknown_name_and_unknown_year_raise(ratios):
    with pytest.raises(KeyError, match="unknown ratio"):
        lookup_ratio(ratios, "pe_ratio", "FY2025")
    with pytest.raises(KeyError, match="no value"):
        lookup_ratio(ratios, "roe", "FY2030")


def test_latest_year_and_full_year_dict(ratios):
    assert latest_year(ratios) == "FY2025"
    assert ratios_for_year(ratios, "FY2025")["current_ratio"] == Decimal("1.1000")


def test_scripted_tool_call_returns_the_ratio(ratios):
    tool = make_ratio_tool(ratios)
    model = tool_call_model("get_ratio", {"name": "current_ratio", "year": "FY2025"})
    reply = model.invoke("What was the FY2025 current ratio?")
    call = reply.tool_calls[0]
    assert call["name"] == tool.name == "get_ratio"
    assert tool.invoke(call["args"]) == "1.1000"


def test_malformed_year_is_rejected_by_the_tool_guard(ratios):
    with pytest.raises(ValueError, match="not a fiscal year"):
        lookup_ratio(ratios, "roe", "2025")


def test_new_ratio_names_are_retrievable(ratios):
    assert lookup_ratio(ratios, "pe", "FY2025") == Decimal("22.9762")
    assert lookup_ratio(ratios, "working_capital", "FY2025") == Decimal("30.0000")
