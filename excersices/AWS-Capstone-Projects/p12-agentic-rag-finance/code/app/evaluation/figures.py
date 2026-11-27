"""Deterministic figure check: every number in a non-abstaining answer must appear in the context it was written from.
Plain Python, no model call. It catches a figure the model invented or took from another document (for example 1.25)."""

import re
from decimal import Decimal

_CITATION = re.compile(r"\[[^\]]*\]")  # [trade-surveillance-policy#1], [web:1], [calc:1] are removed first
# A number not glued to a letter or digit, so the 2024 in "FY2024" is not checked.
_NUMBER = re.compile(r"(?<![A-Za-z0-9.])\d+(?:\.\d+)?(?![A-Za-z0-9])")


def _numbers(text: str) -> list[str]:
    return _NUMBER.findall(text)


def unsupported_figures(answer: str, contexts: list[str]) -> list[str]:
    """Numbers in the answer, in order and without repeats, that no context text contains.
    Values are compared as Decimal, so "1.0" and "1.00" match. An empty result means every figure was found."""
    allowed = {Decimal(n) for text in contexts for n in _numbers(text)}
    seen: list[str] = []
    for token in _numbers(_CITATION.sub(" ", answer)):
        if Decimal(token) not in allowed and token not in seen:
            seen.append(token)
    return seen
