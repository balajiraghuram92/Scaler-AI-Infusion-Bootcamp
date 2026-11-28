"""Redact personal data before chunking, so it never reaches the index, the LLM or the logs.

Each pattern is checked: cards need a Luhn check digit, Aadhaar needs a Verhoeff check digit, and a
PAN needs a valid holder-type letter. A random 12-digit order number is therefore not redacted.
Placeholders name the type ([PII_PHONE]), so they never match a question about phones.
Names are a light heuristic only: a capitalised name after an honorific (Mr, Dr, Shri) or after a label
(Name:, Customer:, Contact:). It misses names with no honorific or label, and it can catch a capitalised
phrase after "Customer:". Full names and addresses need an NER tool (for example Presidio) and a test on real
text (DESIGN 8 and open item 18). Regexes are not enough for them.
"""

import re
from collections import Counter
from collections.abc import Callable

from app.security.checksums import luhn_valid, verhoeff_valid

_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_AADHAAR = re.compile(r"(?<!\d)[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}(?!\d)")
_CARD = re.compile(r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)")
_PAN = re.compile(r"\b[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z]\b")
_PHONE = re.compile(r"(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
_NAME = re.compile(
    r"\b(?:Mr|Mrs|Ms|Mx|Dr|Shri|Smt)\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\b"
    r"|\b(?:Name|Customer|Contact)\s*:\s*[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\b"
)


def _only_digits(text: str) -> str:
    return "".join(ch for ch in text if ch.isdigit())


def _card_ok(match: str) -> bool:
    digits = _only_digits(match)
    return 13 <= len(digits) <= 19 and luhn_valid(digits)


def _aadhaar_ok(match: str) -> bool:
    return verhoeff_valid(_only_digits(match))


_RULES: list[tuple[str, re.Pattern[str], Callable[[str], bool]]] = [
    ("EMAIL", _EMAIL, lambda _m: True),
    ("AADHAAR", _AADHAAR, _aadhaar_ok),
    ("CARD", _CARD, _card_ok),
    ("PAN", _PAN, lambda _m: True),
    ("PHONE", _PHONE, lambda _m: True),
    ("NAME", _NAME, lambda _m: True),  # last: it is the weakest rule
]


def redact_pii(text: str) -> tuple[str, Counter[str]]:
    """Return (redacted text, count of each placeholder type). Values are never returned or logged."""
    counts: Counter[str] = Counter()
    for label, pattern, is_valid in _RULES:

        def replace(match: re.Match[str], label: str = label, is_valid: Callable[[str], bool] = is_valid) -> str:
            if not is_valid(match.group(0)):
                return match.group(0)
            counts[label] += 1
            return f"[PII_{label}]"

        text = pattern.sub(replace, text)
    return text, counts
