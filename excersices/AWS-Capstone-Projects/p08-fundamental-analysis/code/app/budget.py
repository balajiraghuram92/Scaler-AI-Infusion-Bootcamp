"""Per-run USD cap (27 Nov open item 4; cap chosen 28 Nov, reference default, learner may change).

Spend is estimated from the token counts each reply reports (usage_metadata), priced with costs.py. The cap is checked
before each call, so one call can overshoot the cap by at most its own cost. A reply with no usage counts as zero.
Build one graph per run: a graph that is reused shares its budget.
"""

from decimal import Decimal

from app.costs import SMALL, Tier, cost_per_question

DEFAULT_CAP_USD = Decimal("0.05")  # reference default; a six-call fixture run costs far less (tests/test_budget.py)


class BudgetExceeded(RuntimeError):
    """Raised before a call when the run has already spent the cap. The caller turns it into an error report."""


class RunBudget:
    def __init__(self, cap_usd: Decimal = DEFAULT_CAP_USD, tier: Tier = SMALL) -> None:
        if cap_usd <= 0:
            raise ValueError("the USD cap must be positive")
        self.cap_usd = cap_usd
        self.tier = tier
        self.spent = Decimal(0)
        self.calls = 0

    def check(self) -> None:
        if self.spent >= self.cap_usd:
            raise BudgetExceeded(f"run stopped: spent {self.spent} USD, the cap is {self.cap_usd} USD")

    def charge(self, input_tokens: int, output_tokens: int) -> None:
        self.calls += 1
        self.spent += cost_per_question(input_tokens, output_tokens, self.tier)
