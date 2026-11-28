"""Three-agent trade call: Python sets the stance, the model only writes words, and analysts return text."""

from app.agents.trade_call import bear_analyst, bull_analyst, portfolio_manager
from app.finance.fixtures_io import load_statements
from app.finance.ratios import compute_all, to_state_form
from tests.helpers import BEAR_REPLY, BULL_REPLY, FIXTURES, PM_REPLY, PromptRecorder, scripted


def base_state() -> dict:
    return {
        "ratios": to_state_form(compute_all(load_statements(FIXTURES))),
        "summary": {},
        "news_draft": {"bullets": ["Lease signed [N1]."]},
        "bull_case": "bull text",
        "bear_case": "bear text",
        "recalled_notes": ["BHLX: earlier run"],
    }


def test_python_stance_overrides_the_stance_the_model_names():
    recorder = PromptRecorder()
    llm = scripted(PM_REPLY, recorder=recorder)  # PM_REPLY names SELL
    update = portfolio_manager(base_state(), llm=llm)
    assert update["trade_call"]["stance"] == "HOLD"  # FY2025 ratios give HOLD in Python
    assert "set the stance to HOLD" in recorder.prompts[0]
    assert "BHLX: earlier run" in recorder.prompts[0]
    assert update["trade_call"]["key_risk"]


def test_invalid_pm_reply_keeps_the_python_stance_and_warns():
    update = portfolio_manager(base_state(), llm=scripted("no", "no"))
    assert update["trade_call"]["stance"] == "HOLD"
    assert update["warnings"][0].startswith("PM rationale skipped")


def test_analysts_return_their_text():
    assert bull_analyst(base_state(), llm=scripted(BULL_REPLY))["bull_case"] == BULL_REPLY
    assert bear_analyst(base_state(), llm=scripted(BEAR_REPLY))["bear_case"] == BEAR_REPLY


def test_watchlist_comes_from_python_and_has_three_items():
    update = portfolio_manager(base_state(), llm=scripted(PM_REPLY))
    assert len(update["trade_call"]["watchlist"]) == 3
    assert update["trade_call"]["watchlist"][0].startswith("current_ratio 1.1000")


def test_a_number_the_pm_invents_is_reported_as_a_warning():
    invented = '{"rationale": "Margins reached 45 percent.", "key_risk": "Liquidity is thin."}'
    update = portfolio_manager(base_state(), llm=scripted(invented))
    assert update["trade_call"]["stance"] == "HOLD"  # the stance does not depend on the words
    assert update["warnings"][0] == "PM text has numbers not found in the facts: 45"
    # "Liquidity is thin." names no ratio, so the spot-the-leak check (27 Nov) also warns.
    assert any("names no ratio" in warning for warning in update["warnings"])
