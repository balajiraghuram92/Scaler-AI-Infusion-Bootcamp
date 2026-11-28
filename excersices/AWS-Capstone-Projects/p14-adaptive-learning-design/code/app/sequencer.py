"""Playlist sequencing: the prompt the LLM sees, the checks its reply must pass, and the rule-based fallback.

The LLM orders lessons. It never creates them. validate_playlist is the safety layer: a reply with an
id that was not in the candidate pool is rejected, not repaired (the most dangerous hallucination here).
"""

import json

from app.domain import LessonBrief


class PlaylistRejected(ValueError):
    """The LLM reply broke a rule. The caller falls back to rule_based_order."""


def build_sequence_prompt(level: str, candidates: list[LessonBrief], history: list[str]) -> str:
    lines = [f"- {c.lesson_id}: {c.title} (objective: {c.objective})" for c in candidates]
    return (
        "You order lessons for one learner. Choose and order the best lessons from the candidate list. "
        "Use only ids from the list, and do not repeat an id. Reply with JSON only, shaped as "
        '{"lesson_ids": ["<id>", ...]}.\n'
        f"Learner level: {level}\n"
        f"Recent lessons, newest first: {', '.join(history) or 'none'}\n"
        "Candidates:\n" + "\n".join(lines)
    )


def validate_playlist(raw: str, candidate_ids: list[str], min_items: int, max_items: int) -> list[str]:
    text = raw.strip()
    if text.startswith("```"):  # tolerate a fenced reply, as the generator does
        text = text.strip("`").removeprefix("json").strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise PlaylistRejected("reply is not JSON") from exc
    ids = data.get("lesson_ids") if isinstance(data, dict) else None
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
        raise PlaylistRejected("lesson_ids must be a list of strings")
    if not min_items <= len(ids) <= max_items:
        raise PlaylistRejected(f"expected {min_items} to {max_items} ids, got {len(ids)}")
    if len(set(ids)) != len(ids):
        raise PlaylistRejected("duplicate ids in the reply")
    allowed = set(candidate_ids)
    invented = [i for i in ids if i not in allowed]
    if invented:
        raise PlaylistRejected(f"ids not in the candidate pool: {invented[:3]}")
    return ids


def rule_based_order(candidates: list[LessonBrief], history: list[str]) -> list[str]:
    """Fallback order: lessons not seen recently first, then the rest, both in catalogue order."""
    seen = set(history)
    unseen = [c.lesson_id for c in candidates if c.lesson_id not in seen]
    recent = [c.lesson_id for c in candidates if c.lesson_id in seen]
    return unseen + recent
