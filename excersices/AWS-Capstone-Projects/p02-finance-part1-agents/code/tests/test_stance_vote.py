"""Stance vote (DESIGN open question 8, decided 28 Nov): off by default, five paths when on, Python keeps the stance."""

import pytest

from app.agents.stance_vote import AGREE, DISAGREE, stance_vote_warnings
from app.agents.trade_call import portfolio_manager
from app.finance.fixtures_io import load_price
from app.graph import build_graph
from app.market.stub_source import StubMarketSource
from app.memory.store import InMemoryEpisodicStore
from tests.helpers import FIXTURES, PM_REPLY, PromptRecorder, happy_path_replies, scripted
from tests.test_trade_call import base_state


def vote(label: str) -> str:
    return f"Briefly, the ratios point this way.\nFINAL: {label}"


def test_the_pm_makes_one_call_when_the_vote_is_off():
    recorder = PromptRecorder()
    portfolio_manager(base_state(), llm=scripted(PM_REPLY, recorder=recorder))
    assert len(recorder.prompts) == 1  # default vote_paths=0 keeps the cost at one call


def test_a_unanimous_agreement_adds_no_warning():
    recorder = PromptRecorder()
    llm = scripted(PM_REPLY, *[vote(AGREE)] * 5, recorder=recorder)
    update = portfolio_manager(base_state(), llm=llm, vote_paths=5)
    assert update["trade_call"]["stance"] == "HOLD"
    assert "warnings" not in update
    assert len(recorder.prompts) == 6  # one PM call and five votes
    assert recorder.count_prefix("A rule in Python set the stance to HOLD") == 5


def test_a_disagreeing_majority_warns_and_keeps_the_python_stance():
    replies = [vote(DISAGREE)] * 3 + [vote(AGREE)] * 2
    update = portfolio_manager(base_state(), llm=scripted(PM_REPLY, *replies), vote_paths=5)
    assert update["trade_call"]["stance"] == "HOLD"
    assert update["warnings"] == [
        "stance vote disagrees with HOLD (DISAGREE, DISAGREE, DISAGREE, AGREE, AGREE)",
    ]


def test_a_split_vote_warns_that_no_majority_exists():
    labels = [AGREE, AGREE, DISAGREE, DISAGREE, "UNSURE"]
    warnings = stance_vote_warnings(scripted(*[vote(label) for label in labels]), "HOLD", "facts", paths=5)
    assert warnings == [
        "stance vote split with no majority (AGREE, AGREE, DISAGREE, DISAGREE, UNSURE); "
        "the stance HOLD stands, check it by hand",
    ]


def test_a_vote_reply_without_a_final_line_fails_fast():
    with pytest.raises(ValueError, match="FINAL"):
        stance_vote_warnings(scripted("I agree.", "I agree.", "I agree."), "HOLD", "facts", paths=3)


def test_the_graph_runs_the_vote_when_asked_and_not_otherwise():
    replies = happy_path_replies()
    recorder = PromptRecorder()
    llm = scripted(*replies[:8], *[vote(AGREE)] * 5, replies[8], recorder=recorder)
    graph = build_graph(
        llm=llm,
        market=StubMarketSource(load_price(FIXTURES)),
        store=InMemoryEpisodicStore(),
        data_dir=FIXTURES,
        pm_vote_paths=5,
    )
    result = graph.invoke({"ticker": "BHLX", "as_of": "2026-11-20"}, config={"configurable": {"user_id": "user-asha"}})
    assert result["warnings"] == []
    assert len(recorder.prompts) == 14  # the nine happy-path calls plus five votes
