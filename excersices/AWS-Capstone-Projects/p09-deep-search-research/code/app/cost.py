"""Run cost in plain Decimal. Every attempt (the first plan and each re-plan) calls the model and searches again,
so cost scales with attempts. Prices come from the price sheet on the run day; none is hard-coded here."""
from dataclasses import dataclass
from decimal import Decimal

MILLION = Decimal(1_000_000)
CENT_4 = Decimal("0.0001")


@dataclass(frozen=True)
class Prices:
    input_per_million: Decimal   # USD per one million input tokens
    output_per_million: Decimal  # USD per one million output tokens
    search_credit: Decimal       # USD per search call


def attempt_cost(input_tokens: int, output_tokens: int, searches: int, prices: Prices) -> Decimal:
    """Cost of one attempt: its model tokens plus its searches."""
    if min(input_tokens, output_tokens, searches) < 0:
        raise ValueError("tokens and searches must not be negative")
    model = (
        Decimal(input_tokens) * prices.input_per_million / MILLION
        + Decimal(output_tokens) * prices.output_per_million / MILLION
    )
    return model + searches * prices.search_credit


def run_cost(attempts: int, input_tokens: int, output_tokens: int, searches: int, prices: Prices) -> Decimal:
    """Cost of a whole run: attempts times the per-attempt cost. The first plan is attempt 1; re-plans add more.

    Re-planning is what makes a run expensive, so this is the number to watch. The site's upgrade (keep the
    successful results from earlier attempts) would lower `searches`; it is not in the reference code yet.
    """
    if attempts < 1:
        raise ValueError("a run has at least one attempt")
    return (attempts * attempt_cost(input_tokens, output_tokens, searches, prices)).quantize(CENT_4)
