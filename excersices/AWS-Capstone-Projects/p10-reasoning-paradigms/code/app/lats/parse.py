"""Read the three LATS replies. Model output is untrusted: every parser returns a safe default, never raises."""

import json
import re
from typing import Any

SCORE_LINE = re.compile(r"SCORE:\s*(\d+)")
LESSON_LINE = re.compile(r"LESSON:\s*(When .+)")


def parse_proposals(text: str) -> list[dict[str, Any]]:
    """The first JSON array in the reply. Only items with positions and a numeric percent_each count."""
    decoder = json.JSONDecoder()
    for start, char in enumerate(text):
        if char != "[":
            continue
        try:
            items, _ = decoder.raw_decode(text, start)
        except (json.JSONDecodeError, RecursionError):
            continue
        if isinstance(items, list):
            return [item for item in items if _is_trim(item)]
    return []


def _is_trim(item: Any) -> bool:
    """A usable trim: a non-empty list of ticker strings and a percent above 0 and at most 100."""
    if not isinstance(item, dict):
        return False
    positions, percent = item.get("positions"), item.get("percent_each")
    if not isinstance(positions, list) or not positions or not all(isinstance(p, str) for p in positions):
        return False
    return isinstance(percent, (int, float)) and not isinstance(percent, bool) and 0 < percent <= 100


def parse_score(text: str) -> int:
    """'SCORE: 7' gives 7, clamped to 1 to 10. Anything unreadable gives 1 (the lowest score)."""
    found = SCORE_LINE.findall(text)
    return max(1, min(10, int(found[-1]))) if found else 1


def parse_lesson(text: str) -> str | None:
    """'LESSON: When X, do Y.' gives 'When X, do Y.'. No lesson line gives None."""
    found = LESSON_LINE.findall(text)
    return found[-1].strip() if found else None
