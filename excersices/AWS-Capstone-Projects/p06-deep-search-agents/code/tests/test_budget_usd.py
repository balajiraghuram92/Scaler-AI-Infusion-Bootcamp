"""P11. USD cap. A cap is enforced as a token ceiling (Budget.with_usd_cap), so the existing token quotas stop the run.
It is off by default, it needs a price, and a tight cap stops the run with the token-cap reason."""
import asyncio

import pytest

from app.budget import STOP_TOKEN_CAP, Budget
from app.run import run_research
from tests.fakes import make_deps
from tests.loaders import load_brief


def test_no_cap_leaves_the_budget_unchanged():
    budget = Budget()
    assert budget.with_usd_cap(2.0) is budget


def test_a_cap_becomes_a_token_ceiling_at_the_given_price():
    assert Budget(max_tokens=200_000, max_usd=0.10).with_usd_cap(1.0).max_tokens == 100_000


def test_the_ceiling_never_raises_the_token_limit():
    assert Budget(max_tokens=50_000, max_usd=10.0).with_usd_cap(1.0).max_tokens == 50_000


def test_a_cap_without_a_price_is_refused():
    with pytest.raises(ValueError):
        Budget(max_usd=0.10).with_usd_cap(0.0)


def test_a_negative_cap_is_refused():
    with pytest.raises(ValueError):
        Budget(max_usd=-1.0)


def test_a_tight_cap_stops_the_run_at_the_token_cap():
    budget = Budget(max_usd=0.0005).with_usd_cap(1.0)  # 500 tokens in total
    result = asyncio.run(run_research(load_brief(), make_deps(budget=budget)))
    assert result.status == "stopped_early"
    assert STOP_TOKEN_CAP in result.stop_reasons
