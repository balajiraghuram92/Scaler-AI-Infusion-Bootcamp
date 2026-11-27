"""Narrative number check (27 Nov open-items pass). Python decides which numbers an analyst may quote.

A number written with d decimal places matches an allowed value when that value, rounded to d places, is equal.
Allowed values: each metric, the same metric times 100 (for percents), each fiscal year in the input, and the
rule numbers the prompt quotes (the 20% stress). Anything else is a number the metrics do not hold, so the report fails.
"""

import re
from collections.abc import Iterable
from decimal import Decimal

from app.ratios import round_to

NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")  # "Q4" and "e.g." are not numbers; "6.6x" is 6.6


def allowed_values(metrics: dict[str, Decimal], years: Iterable[int], rule_numbers: Iterable[Decimal]) -> list[Decimal]:
    values: list[Decimal] = []
    for value in metrics.values():
        values += [value, value * 100]
    values += [Decimal(year) for year in years]
    values += list(rule_numbers)
    return values


def unmatched(text: str, allowed: list[Decimal]) -> list[str]:
    """The numbers in text that no allowed value explains, in the order they appear."""
    missed: list[str] = []
    for token in NUMBER.findall(text):
        places = len(token.split(".")[1]) if "." in token else 0
        quantum = Decimal(1).scaleb(-places)  # 0 places -> 1, 2 places -> 0.01
        wanted = Decimal(token)
        if not any(round_to(value, quantum) == wanted for value in allowed):
            missed.append(token)
    return missed
