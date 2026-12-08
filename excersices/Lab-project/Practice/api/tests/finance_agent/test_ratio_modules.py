"""Ratio split (27 Nov pass): the 18 ratios live in three modules, and the registry re-exports them. Offline."""

from decimal import Decimal

import pytest

from bots.finance_agent.finance.fixtures_io import load_statements
from bots.finance_agent.finance.ratios import RATIO_FUNCS, current_ratio, roe
from tests.finance_agent.helpers import FIXTURES


def test_the_registry_holds_eighteen_ratios():
    assert len(RATIO_FUNCS) == 18


def test_each_ratio_is_defined_in_the_module_named_for_its_family():
    assert RATIO_FUNCS["roe"].__module__ == "bots.finance_agent.finance.ratios_core"
    assert RATIO_FUNCS["current_ratio"].__module__ == "bots.finance_agent.finance.ratios_liquidity"


def test_re_exports_still_work():
    year = load_statements(FIXTURES).years["FY2025"]
    assert roe(year) == RATIO_FUNCS["roe"](year)
    assert current_ratio(year) == Decimal("1.1000")


def test_a_zero_denominator_names_the_ratio():
    year = load_statements(FIXTURES).years["FY2025"].model_copy(update={"shareholders_equity": Decimal(0)})
    with pytest.raises(ValueError, match="roe: denominator is zero"):
        roe(year)
