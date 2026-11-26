"""Episodic memory behind a small store interface. Every call takes user_id; nothing reads across users."""

from typing import Protocol


class EpisodicStore(Protocol):
    def put(self, user_id: str, note: str) -> None: ...

    def recent(self, user_id: str, limit: int = 3) -> list[str]: ...


def _require_user(user_id: str) -> str:
    if not user_id:
        raise ValueError("user_id is required for every episodic memory call")
    return user_id


class InMemoryEpisodicStore:
    """Process memory only. Notes are lost on restart. A Postgres store replaces it later (ADR-002)."""

    def __init__(self) -> None:
        self._notes: dict[str, list[str]] = {}

    def put(self, user_id: str, note: str) -> None:
        self._notes.setdefault(_require_user(user_id), []).append(note)

    def recent(self, user_id: str, limit: int = 3) -> list[str]:
        notes = self._notes.get(_require_user(user_id), [])
        return list(notes[-limit:]) if limit > 0 else []
