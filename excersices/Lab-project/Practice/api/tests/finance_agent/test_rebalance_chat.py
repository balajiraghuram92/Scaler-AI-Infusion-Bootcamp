"""Lab 2B working memory: the second turn sees the first turn because the caller passes the history back in."""

from decimal import Decimal

from bots.finance_agent.agents.rebalance_chat import rebalance_turn
from bots.finance_agent.finance.rebalance import RebalanceRules
from tests.finance_agent.helpers import PromptRecorder, scripted

WEIGHTS = {"Technology": Decimal("40"), "Healthcare": Decimal("20"), "Utilities": Decimal("10"),
           "Energy": Decimal("10"), "Financials": Decimal("20")}


def test_second_turn_prompt_contains_the_first_turn_and_its_reply():
    recorder = PromptRecorder()
    llm = scripted("Sell 8 percent Technology.", "Energy goes to Utilities.", recorder=recorder)
    reply1, history = rebalance_turn([], "Market is volatile; what now?", llm=llm, weights=WEIGHTS,
                                     rules=RebalanceRules())
    reply2, history = rebalance_turn(history, "Exit Energy, put it in Utilities.", llm=llm, weights=WEIGHTS,
                                     rules=RebalanceRules())
    assert reply1 == "Sell 8 percent Technology."
    assert reply2 == "Energy goes to Utilities."
    assert len(history) == 4
    assert 'user: """Market is volatile; what now?"""' in recorder.prompts[1]
    assert 'assistant: """Sell 8 percent Technology."""' in recorder.prompts[1]


def test_first_turn_reports_the_rule_violation_from_code():
    recorder = PromptRecorder()
    rebalance_turn([], "What should I do?", llm=scripted("Trim Technology.", recorder=recorder),
                   weights=WEIGHTS, rules=RebalanceRules())
    assert "RULE VIOLATIONS: Technology is 40 percent, above the 35 percent cap" in recorder.prompts[0]
