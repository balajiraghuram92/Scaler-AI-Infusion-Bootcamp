"""Episodic memory behind a small store interface. Every call takes user_id; nothing reads across users."""

from typing import Protocol

MAX_NOTES_PER_USER = 50  # upkeep: the oldest notes are forgotten first (decay scoring is a later phase)


class EpisodicStore(Protocol):
    def put(self, user_id: str, note: str) -> None: ...

    def recent(self, user_id: str, limit: int = 3) -> list[str]: ...


def _require_user(user_id: str) -> str:
    if not user_id:
        raise ValueError("user_id is required for every episodic memory call")
    return user_id


class InMemoryEpisodicStore:
    """Process memory only. Notes are lost on restart. A Postgres store replaces it later (ADR-002)."""

    def __init__(self, max_notes: int = MAX_NOTES_PER_USER) -> None:
        if max_notes < 1:
            raise ValueError("max_notes must be at least 1")
        self._max = max_notes
        self._notes: dict[str, list[str]] = {}

    def put(self, user_id: str, note: str) -> None:
        notes = self._notes.setdefault(_require_user(user_id), [])
        notes.append(note)
        del notes[: -self._max]  # keep only the newest max_notes for this user

    def recent(self, user_id: str, limit: int = 3) -> list[str]:
        notes = self._notes.get(_require_user(user_id), [])
        return list(notes[-limit:]) if limit > 0 else []
