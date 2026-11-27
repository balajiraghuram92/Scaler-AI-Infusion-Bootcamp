"""Walk-forward backtest: quiet weeks are zero returns, the risk veto wins, costs hit both sides, and decisions see only the past."""

import json
import math
import statistics

import pytest

from app.backtest.harness import from_committee_result, price_on_or_before, random_decide, run_backtest, walk_forward
from app.backtest.metrics import Trade, max_drawdown, sharpe, summarize, weekly_returns
from helpers import FIXTURES

FIX = json.loads((FIXTURES / "backtest_prices.json").read_text(encoding="utf-8"))
PERIODS = FIX["periods"]
PRICES = {ticker: [(day, close) for day, close in rows] for ticker, rows in FIX["prices"].items()}


def hold(ticker, as_of):
    return {"action": "HOLD", "size_pct": 0.0, "vetoed": False}


def test_a_buy_gains_its_size_times_the_move():
    trade = Trade("2026-07-03", "2026-07-10", "TLX", "BUY", 2.0, 100.0, 105.0)
    assert trade.move == pytest.approx(0.05)
    assert weekly_returns([trade], ["2026-07-10"])[0] == pytest.approx(0.001)


def test_a_sell_gains_when_the_price_falls():
    assert Trade("d1", "d2", "MNB", "SELL", 1.0, 100.0, 90.0).move == pytest.approx(0.10)


def test_quiet_weeks_are_zero_returns_not_missing_weeks():
    trade = Trade("2026-07-03", "2026-07-10", "TLX", "BUY", 2.0, 100.0, 105.0)
    returns = weekly_returns([trade], PERIODS[1:4])
    assert len(returns) == 3
    assert returns[1:] == [0.0, 0.0]


def test_costs_are_paid_on_entry_and_on_exit():
    flat = Trade("d1", "d2", "QRS", "BUY", 100.0, 100.0, 100.0)
    assert weekly_returns([flat], ["d2"], cost_per_side=0.001)[0] == pytest.approx(-0.002)


def test_max_drawdown_is_the_worst_fall_from_a_peak():
    assert max_drawdown([100.0, 120.0, 90.0, 110.0]) == pytest.approx(-0.25)


def test_sharpe_is_zero_without_any_spread():
    assert sharpe([0.0, 0.0, 0.0]) == 0.0


def test_sharpe_is_mean_over_sample_deviation_scaled_by_root_52():
    returns = [0.02, 0.0, 0.04, 0.02]
    expected = statistics.mean(returns) / statistics.stdev(returns) * math.sqrt(52)
    assert sharpe(returns) == pytest.approx(expected)


def test_summary_of_one_winning_trade():
    trade = Trade("2026-07-03", "2026-07-10", "TLX", "BUY", 2.0, 100.0, 105.0)
    summary = summarize([trade], weekly_returns([trade], PERIODS[1:2]))
    assert summary["trades"] == 1
    assert summary["hit_rate"] == 1.0
    assert summary["cumulative_return"] == pytest.approx(0.001)


def test_a_vetoed_or_held_decision_opens_no_position():
    def vetoed(ticker, as_of):
        return {"action": "BUY", "size_pct": 2.0, "vetoed": True}

    assert walk_forward(vetoed, PRICES, PERIODS) == []
    assert walk_forward(hold, PRICES, PERIODS) == []


def test_decisions_only_see_dates_before_the_exit():
    seen = []

    def spy(ticker, as_of):
        seen.append(as_of)
        return {"action": "HOLD", "size_pct": 0.0, "vetoed": False}

    walk_forward(spy, PRICES, PERIODS)
    assert max(seen) == PERIODS[-2]
    assert PERIODS[-1] not in seen


def test_entry_and_exit_use_the_close_on_each_date():
    def tlx_first_week(ticker, as_of):
        if ticker == "TLX" and as_of == PERIODS[0]:
            return {"action": "BUY", "size_pct": 1.0, "vetoed": False}
        return {"action": "HOLD", "size_pct": 0.0, "vetoed": False}

    trades = walk_forward(tlx_first_week, PRICES, PERIODS)
    assert len(trades) == 1
    assert trades[0].entry == 100.0
    assert trades[0].exit == 102.0


def test_a_holiday_uses_the_last_close_before_it():
    series = [("2026-07-02", 99.0), ("2026-07-09", 101.0)]
    assert price_on_or_before(series, "2026-07-03") == 99.0
    assert price_on_or_before(series, "2026-07-01") is None


def test_the_dry_run_is_repeatable_and_makes_trades():
    first = run_backtest(random_decide, PRICES, PERIODS, cost_per_side=0.001)
    second = run_backtest(random_decide, PRICES, PERIODS, cost_per_side=0.001)
    assert first["summary"] == second["summary"]
    assert first["summary"]["trades"] > 0


def test_committee_outputs_map_to_the_harness_shape():
    assert from_committee_result({"status": "escalated"}, 2.0) == {"action": "HOLD", "size_pct": 0.0, "vetoed": True}
    overridden = {"verdict": {"final_decision": "PASS", "overridden_by_risk": True}}
    assert from_committee_result(overridden, 2.0)["action"] == "HOLD"
    buy = {"verdict": {"final_decision": "BUY", "overridden_by_risk": False}}
    assert from_committee_result(buy, 2.0) == {"action": "BUY", "size_pct": 2.0, "vetoed": False}
