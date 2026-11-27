"""Deterministic figure check: every number in a non-abstaining answer must appear in the context it was written from.
Plain Python, no model call. It catches a figure the model invented or took from another document (for example 1.25).

Numbers written as words ("two business days", "twenty-one days") are checked too, by value, so "two" in an answer
matches "2" in the context. The single word "one" is not checked: it is usually a pronoun ("one of the policies")."""

import re
from decimal import Decimal

_CITATION = re.compile(r"\[[^\]]*\]")  # [trade-surveillance-policy#1], [web:1], [calc:1] are removed first
# A number not glued to a letter or digit, so the 2024 in "FY2024" is not checked.
_NUMBER = re.compile(r"(?<![A-Za-z0-9.])\d+(?:\.\d+)?(?![A-Za-z0-9])")

_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
_UNITS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9}
_SMALL = {"zero": 0, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
          "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
          "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "hundred": 100}  # "one" is left out: a pronoun
# "twenty", "twenty-one", "twenty one", "ten", "hundred"; a whole word only, so "tenant" is not a number.
_WORD = re.compile(
    r"\b(?:(" + "|".join(_TENS) + r")(?:[- ](" + "|".join(_UNITS) + r"))?|(" + "|".join(_SMALL) + r"))\b",
    re.IGNORECASE,
)


def _word_value(match: re.Match[str]) -> Decimal:
    tens, unit, small = match.group(1), match.group(2), match.group(3)
    if small:
        return Decimal(_SMALL[small.lower()])
    return Decimal(_TENS[tens.lower()] + (_UNITS[unit.lower()] if unit else 0))


def _figures(text: str) -> list[tuple[int, str, Decimal]]:
    """Every figure in the text, in order: (position, as written, value)."""
    found = [(m.start(), m.group(0), Decimal(m.group(0))) for m in _NUMBER.finditer(text)]
    found += [(m.start(), m.group(0).lower(), _word_value(m)) for m in _WORD.finditer(text)]
    return sorted(found)


def unsupported_figures(answer: str, contexts: list[str]) -> list[str]:
    """Figures in the answer, in order and without repeats, whose value no context text contains.
    Values are compared as Decimal, so "1.0", "1.00" and "one" -> 1 match. An empty result means every figure was found."""
    allowed = {value for text in contexts for _, _, value in _figures(text)}
    seen: list[str] = []
    for _, token, value in _figures(_CITATION.sub(" ", answer)):
        if value not in allowed and token not in seen:
            seen.append(token)
    return seen
