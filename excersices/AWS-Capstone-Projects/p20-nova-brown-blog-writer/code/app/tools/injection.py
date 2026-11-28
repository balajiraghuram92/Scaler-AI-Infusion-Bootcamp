"""Heuristic check for instruction-like text in search results. A signal for the filter, not a full defence.

It catches obvious injections such as "ignore previous instructions". It does not stop a subtle injection inside
an allowed page; labelled data blocks and the reviewer are the second and third layers (DESIGN section 9).
"""

from __future__ import annotations

import re

PATTERNS = (
    re.compile(r"ignore (all |any |the )?(previous|prior|above) (instructions|prompts?)", re.IGNORECASE),
    re.compile(r"disregard (the |your )?(system|previous|prior) (prompt|instructions)", re.IGNORECASE),
    re.compile(r"\byou are now\b", re.IGNORECASE),
    re.compile(r"\b(reveal|print|show) (your|the) (system )?prompt\b", re.IGNORECASE),
)


def flag_instruction_text(text: str) -> list[str]:
    """Return the patterns that matched. An empty list means nothing was flagged."""
    return [pattern.pattern for pattern in PATTERNS if pattern.search(text)]
