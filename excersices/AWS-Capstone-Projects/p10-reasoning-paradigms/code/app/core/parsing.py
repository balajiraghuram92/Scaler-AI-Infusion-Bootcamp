"""Pull JSON out of model text. Model output is untrusted: parse it, validate it, never eval it."""

import json
from typing import Any

from pydantic import ValidationError

from app.core.schemas import DeskAnswer


def find_json_object(text: str, required: tuple[str, ...]) -> dict[str, Any] | None:
    """Return the first JSON object in the text that holds every required key."""
    decoder = json.JSONDecoder()
    for start, char in enumerate(text):
        if char != "{":
            continue
        try:
            obj, _ = decoder.raw_decode(text, start)
        except (json.JSONDecodeError, RecursionError):  # a reply nested too deep is unreadable, not a crash
            continue
        if isinstance(obj, dict) and all(key in obj for key in required):
            return obj
    return None


def parse_answer(text: str) -> DeskAnswer | None:
    obj = find_json_object(text, ("ranking", "calls"))
    if obj is None:
        return None
    try:
        return DeskAnswer.model_validate(obj)
    except ValidationError:
        return None
