"""Narrative number check (27 Nov open-items pass; number words 28 Nov). Python decides which numbers an analyst may quote.

A number written with d decimal places matches an allowed value when that value, rounded to d places, is equal.
Allowed values: each metric, the same metric times 100 (for percents), each fiscal year in the input, and the
rule numbers the prompt quotes (the 20% stress). Anything else is a number the metrics do not hold, so the report fails.

28 Nov: number words count too ("twenty-five percent", "three times"), but only when a unit word follows. "One of the
reasons" is prose, so it is not checked. Digit runs and words are both compared with the allowed values.
"""

import re
from collections.abc import Iterable
from decimal import Decimal

from app.ratios import round_to

NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")  # "Q4" and "e.g." are not numbers; "6.6x" is 6.6
ONES = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
TEENS = ("ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
TENS = ("twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
WORD_VALUES = {"zero": 0}
WORD_VALUES |= {word: index + 1 for index, word in enumerate(ONES + TEENS)}
WORD_VALUES |= {word: (index + 2) * 10 for index, word in enumerate(TENS)}
UNITS = r"(?:percent|per cent|points?|times|million|billion|years?|quarters?)"
WORD_NUMBER = re.compile(
    rf"\b(?:(?P<tens>{'|'.join(TENS)})[- ](?P<ones>{'|'.join(ONES)})|(?P<word>{'|'.join(WORD_VALUES)}))\b"
    rf"(?=\s+{UNITS}\b)",
    re.IGNORECASE,
)


def allowed_values(metrics: dict[str, Decimal], years: Iterable[int], rule_numbers: Iterable[Decimal]) -> list[Decimal]:
    values: list[Decimal] = []
    for value in metrics.values():
        values += [value, value * 100]
    values += [Decimal(year) for year in years]
    values += list(rule_numbers)
    return values


def _word_value(match: re.Match[str]) -> tuple[str, Decimal]:
    """The text as written and its value. 'twenty-five' is 25; 'three' is 3."""
    if match.group("word"):
        word = match.group("word").lower()
        return word, Decimal(WORD_VALUES[word])
    tens, ones = match.group("tens").lower(), match.group("ones").lower()
    return f"{tens}-{ones}", Decimal(WORD_VALUES[tens] + WORD_VALUES[ones])


def _tokens(text: str) -> list[tuple[int, str, Decimal, int]]:
    """(position, text as written, value, decimal places) for every digit run and every checked number word."""
    found = [
        (m.start(), m.group(0), Decimal(m.group(0)), len(m.group(0).split(".")[1]) if "." in m.group(0) else 0)
        for m in NUMBER.finditer(text)
    ]
    for match in WORD_NUMBER.finditer(text):
        written, value = _word_value(match)
        found.append((match.start(), written, value, 0))
    return sorted(found)


def unmatched(text: str, allowed: list[Decimal]) -> list[str]:
    """The numbers in text that no allowed value explains, in the order they appear in the text."""
    missed: list[str] = []
    for _, written, wanted, places in _tokens(text):
        quantum = Decimal(1).scaleb(-places)  # 0 places -> 1, 2 places -> 0.01
        if not any(round_to(value, quantum) == wanted for value in allowed):
            missed.append(written)
    return missed
