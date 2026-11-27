"""Full graph, offline: happy path, the news loop inside the real graph, and per-user memory isolation."""

import pytest

from app.finance.fixtures_io import load_price
from app.graph import build_graph
from app.market.stub_source import StubMarketSource
from app.memo import DISCLAIMER, build_memo
from app.memory.store import InMemoryEpisodicStore
from tests.helpers import (
    BEAR_REPLY,
    BULL_REPLY,
    DRAFT_REPLY,
    FAIL_REPLY,
    FINISH_REPLY,
    FIXTURES,
    JOURNAL_REPLY,
    LOOKUP_REPLY,
    PM_REPLY,
    SUMMARY_REPLY,
    PromptRecorder,
    happy_path_replies,
    scripted,
)


def run(store: InMemoryEpisodicStore, user_id: str, llm) -> dict:
    graph = build_graph(
        llm=llm,
        market=StubMarketSource(load_price(FIXTURES)),
        store=store,
        data_dir=FIXTURES,
    )
    return graph.invoke(
        {"ticker": "BHLX", "as_of": "2026-11-20"},
        config={"configurable": {"user_id": user_id}},
    )


def test_happy_path_runs_offline_and_the_memo_has_the_disclaimer():
    recorder = PromptRecorder()
    result = run(InMemoryEpisodicStore(), "user-asha", scripted(*happy_path_replies(), recorder=recorder))
    assert result["trade_call"]["stance"] == "HOLD"
    assert result["lookups"] == ["current_ratio FY2025 = 1.1000"]
    assert len(result["summary"]["quotes"]) == 2
    assert result["warnings"] == []
    # ratio lookup x2 (one lookup, then finish), summary, writer, evaluator, bull, bear, PM, journal
    assert len(recorder.prompts) == 9
    memo = build_memo(result)
    assert "Stance: HOLD" in memo
    assert DISCLAIMER in memo


def test_news_loop_inside_the_graph_writes_exactly_three_drafts_on_failure():
    recorder = PromptRecorder()
    replies = [
        LOOKUP_REPLY,
        FINISH_REPLY,
        SUMMARY_REPLY,
        DRAFT_REPLY, FAIL_REPLY,  # writer round 1, evaluator fails
        DRAFT_REPLY, FAIL_REPLY,  # writer round 2, evaluator fails
        DRAFT_REPLY, FAIL_REPLY,  # writer round 3, evaluator fails: loop must stop here
        BULL_REPLY,
        BEAR_REPLY,
        PM_REPLY,
        JOURNAL_REPLY,
    ]
    result = run(InMemoryEpisodicStore(), "user-asha", scripted(*replies, recorder=recorder))
    assert recorder.count_prefix("ROLE: news writer") == 3
    assert result["news_round"] == 3
    assert any("not verified after 3 rounds" in warning for warning in result["warnings"])


def test_episodic_memory_is_isolated_per_user_and_recalled_for_the_same_user():
    store = InMemoryEpisodicStore()
    run(store, "user-asha", scripted(*happy_path_replies()))
    other = run(store, "user-ravi", scripted(*happy_path_replies()))
    assert other["recalled_notes"] == []
    again = run(store, "user-asha", scripted(*happy_path_replies()))
    assert len(again["recalled_notes"]) == 1
    assert again["recalled_notes"][0].startswith("BHLX: stance HOLD")


def test_the_saved_note_carries_the_journal_lesson():
    store = InMemoryEpisodicStore()
    run(store, "user-asha", scripted(*happy_path_replies()))
    assert store.recent("user-asha") == [
        "BHLX: stance HOLD; key risk: A current ratio of 1.1 leaves little room for delay.; "
        "lesson: Watch the current ratio against the 1.2 buy line."
    ]


def test_a_bad_ticker_is_stopped_before_any_model_call():
    recorder = PromptRecorder()
    graph = build_graph(
        llm=scripted(recorder=recorder),
        market=StubMarketSource(load_price(FIXTURES)),
        store=InMemoryEpisodicStore(),
        data_dir=FIXTURES,
    )
    with pytest.raises(ValueError, match="not a ticker"):
        graph.invoke({"ticker": "bhlx", "as_of": "2026-11-20"}, config={"configurable": {"user_id": "user-asha"}})
    assert recorder.prompts == []


def test_missing_user_id_is_rejected_before_any_model_call():
    graph = build_graph(
        llm=scripted(),
        market=StubMarketSource(load_price(FIXTURES)),
        store=InMemoryEpisodicStore(),
        data_dir=FIXTURES,
    )
    with pytest.raises(ValueError, match="user_id is missing"):
        graph.invoke({"ticker": "BHLX", "as_of": "2026-11-20"})
