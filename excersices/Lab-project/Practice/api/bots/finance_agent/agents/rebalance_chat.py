"""Lab 2B working memory: the chat history is passed in and handed back. The caller keeps it, as the notepad.

The batch graph does not run this chat. It is a separate turn function, tested on its own (ADR-002 explains why
the batch run has no multi-turn memory).
"""

from decimal import Decimal

from langchain_core.runnables import Runnable

from bots.finance_agent.core.llm_calls import ask_text
from bots.finance_agent.finance.prompts import rebalance_prompt
from bots.finance_agent.finance.rebalance import RebalanceRules, rule_violations


def rebalance_turn(
    history: list[dict[str, str]],
    user_text: str,
    *,
    llm: Runnable,
    weights: dict[str, Decimal],
    rules: RebalanceRules,
) -> tuple[str, list[dict[str, str]]]:
    """Answer one turn. Returns (reply, new_history); the caller passes new_history into the next turn."""
    violations = rule_violations(weights, rules)  # code states the rules; the model proposes the fix
    reply = ask_text(llm, rebalance_prompt(history, user_text, weights, violations))
    new_history = [*history, {"role": "user", "content": user_text}, {"role": "assistant", "content": reply}]
    return reply, new_history
