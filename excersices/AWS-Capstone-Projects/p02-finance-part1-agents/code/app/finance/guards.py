"""Guardrails: input (ticker), tool (fiscal year) and output (numbers the model adds that no fact supports).

Rules are code, so they hold whatever the model replies. Each guard fails with a ValueError that names the rule.
"""

import re
from decimal import Decimal

TICKER = re.compile(r"[A-Z]{1,5}")
FISCAL_YEAR = re.compile(r"FY\d{4}")
# A number not glued to a letter or a dot, so "FY2025" yields nothing and "1.1" yields "1.1".
NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")


def check_ticker(ticker: str) -> str:
    """Input guardrail: 1 to 5 capital letters. Anything else stops the run before a data call."""
    if not TICKER.fullmatch(ticker):
        raise ValueError(f"'{ticker}' is not a ticker: use 1 to 5 capital letters, such as BHLX")
    return ticker


def check_year(year: str) -> str:
    """Tool guardrail: the model may only name a fiscal year in the form FY2025."""
    if not FISCAL_YEAR.fullmatch(year):
        raise ValueError(f"'{year}' is not a fiscal year: use the form FY2025")
    return year


def numbers_in(text: str) -> set[Decimal]:
    """Every plain number in the text, as Decimal (so 1.1 and 1.1000 compare equal)."""
    return {Decimal(match) for match in NUMBER.findall(text)}


def unsupported_numbers(text: str, facts: str) -> list[str]:
    """Output guardrail: return the numbers in `text` that appear nowhere in `facts`, sorted."""
    allowed = numbers_in(facts)
    return sorted(str(value) for value in numbers_in(text) - allowed)
