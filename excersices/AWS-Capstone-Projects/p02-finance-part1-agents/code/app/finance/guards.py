"""Guardrails: input (ticker), tool (fiscal year, restricted tickers), output (unsupported numbers, account-like
numbers, risks with no ratio behind them) and task (JSON contract, in ask_json).

Rules are code, so they hold whatever the model replies. Each guard fails with a ValueError that names the rule,
except the output checks, which return what they found so the memo can carry a warning.
"""

import re
from collections.abc import Iterable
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


ACCOUNT_LIKE = re.compile(r"(?<!\d)\d{8,}(?!\d)")  # 8 or more digits in a row look like an account or card number


def check_not_restricted(ticker: str, restricted: frozenset[str]) -> str:
    """Tool guardrail: a ticker on the bank's restricted list never reaches the data API. The list is a learner decision."""
    if ticker in restricted:
        raise ValueError(f"'{ticker}' is on the restricted list, so no data call is made")
    return ticker


def account_like_numbers(text: str) -> list[str]:
    """Output guardrail: runs of 8 or more digits look like account numbers and do not belong in a memo."""
    return sorted(set(ACCOUNT_LIKE.findall(text)))


def risks_without_ratio(risks: list[str], ratio_keys: Iterable[str]) -> list[str]:
    """Spot-the-leak check (Lab 2F): each risk must name a ratio, written with spaces (for example 'debt to equity')."""
    patterns = []
    for key in ratio_keys:
        words = key.replace("_", " ")
        patterns.append(re.compile(rf"\b{re.escape(words)}\b", re.IGNORECASE))
    return [risk for risk in risks if not any(pattern.search(risk) for pattern in patterns)]
