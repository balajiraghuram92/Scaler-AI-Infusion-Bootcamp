"""The desk manager: plan, execute, validate, re-plan with the problems (at most twice), then the memo with code-written lines."""
import json
from decimal import Decimal

import pytest

from app.fin.orchestrate import MAX_REPLAN_ATTEMPTS, deep_search
from app.fin.synth import confidence_score
from app.fin.models import ValidationResult
from tests.fin_fakes import FakeMetrics, load_fixture, make_ctx, nvda_metrics

QUESTION = "Compare NVIDIA, AMD and Intel on growth, margins and risk."
TICKERS = ["NVDA", "AMD", "INTC"]
PLAN = json.dumps(load_fixture("fin_plan.json"))
COMPARE = "NVIDIA revenue was 60922.0 million; AMD and Intel trail."
DRAFT = "The draft quotes NVIDIA at 60922.0 million."
MEMO = "NVIDIA's revenue was 60922.0 million [1]. AMD carries a P/E of 195.3."


class BadNvidaMetrics(FakeMetrics):
    """NVIDIA's gross margin comes back impossible (727.0), as in the site's units-bug example."""

    def get_metrics(self, ticker):
        if ticker == "NVDA":
            self.calls.append(ticker)
            return nvda_metrics().model_copy(update={"gross_margin": Decimal("727.0")})
        return super().get_metrics(ticker)


def test_clean_run_completes_on_the_first_attempt_with_one_warning():
    ctx = make_ctx([PLAN, COMPARE, DRAFT, MEMO])

    result = deep_search(QUESTION, TICKERS, ctx)

    assert result.attempts == 1
    assert result.status == "complete after 1 attempt(s)"
    assert result.confidence == 0.85  # one warning (AMD's P/E), computed in code
    assert "**Confidence:** 85%" in result.memo
    assert "Warning: AMD: P/E of 195.3 is extreme" in result.memo
    assert MEMO in result.memo


def test_one_failed_tool_triggers_one_replan_that_fixes_it():
    ctx = make_ctx([PLAN, PLAN, COMPARE, DRAFT, MEMO], metrics=FakeMetrics(failures={"AMD": 1}))

    result = deep_search(QUESTION, TICKERS, ctx)

    assert result.attempts == 2
    assert result.status == "complete after 2 attempt(s)"
    assert result.validation is not None and result.validation.gaps == []


def test_a_tool_that_is_down_all_day_stops_after_the_last_replan_and_says_so():
    ctx = make_ctx([PLAN, PLAN, PLAN, MEMO], metrics=FakeMetrics(failures={"AMD": 99}))

    result = deep_search(QUESTION, TICKERS, ctx)

    assert result.attempts == MAX_REPLAN_ATTEMPTS + 1
    assert result.status == "partial: 4 gap(s) remain after 3 attempt(s)"
    assert result.confidence == 0.0  # four gaps: 100 less 100
    assert "Gap: Missing data for AMD" in result.memo
    assert "Gap: Task 6 pending" in result.memo
    assert MEMO in result.memo  # gaps do not block the memo; the memo says what is missing


def test_an_impossible_number_blocks_the_memo_and_is_never_quoted():
    replies = [PLAN, COMPARE, DRAFT] * (MAX_REPLAN_ATTEMPTS + 1)  # errors trigger re-plans too
    ctx = make_ctx(replies, metrics=BadNvidaMetrics())

    result = deep_search(QUESTION, TICKERS, ctx)

    assert result.attempts == 3
    assert result.status == "blocked: 1 impossible number(s); no memo was written"
    assert result.confidence == 0.35  # one error (50) and the AMD P/E warning (15): 100 less 65
    assert "Memo withheld" in result.memo
    assert "727.0" not in result.memo.split("## Checks")[0]  # the memo body does not repeat the bad figure


def test_a_planner_reply_that_is_not_a_plan_fails_cleanly_with_no_searches():
    metrics = FakeMetrics()
    ctx = make_ctx(["Sure! Here is a plan."], metrics=metrics)

    result = deep_search(QUESTION, TICKERS, ctx)

    assert result.status.startswith("failed:")
    assert "no searches were run" in result.status
    assert result.validation is None
    assert metrics.calls == []


def test_an_empty_question_is_refused_before_any_call():
    metrics = FakeMetrics()
    with pytest.raises(ValueError, match="empty"):
        deep_search("   ", TICKERS, make_ctx([PLAN], metrics=metrics))
    assert metrics.calls == []


def test_confidence_is_computed_from_the_checks_not_by_the_model():
    result = ValidationResult(is_valid=False, warnings=["w"], gaps=["g1", "g2"], errors=[])
    assert confidence_score(result) == 0.35  # 100 - 15 - 25 - 25
