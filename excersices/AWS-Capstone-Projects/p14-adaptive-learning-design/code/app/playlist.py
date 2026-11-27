"""Per-learner playlists of ready lesson ids. The warm path pops one id per session.

One playlist per (learner, level). In Redis this is the list `playlist:{learner_id}:{level}` with
RPUSH to refill and LPOP to serve (docs/adr/ADR-006). Here it is an in-process deque. The pop is
atomic under a lock, so two requests on one learner never get the same lesson.
A playlist expires as a whole after ttl_seconds, which covers stale playlists after a level change.
"""

import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class _Playlist:
    expires_at: float
    items: deque[str] = field(default_factory=deque)


class PlaylistStore:
    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self._ttl = ttl_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._lists: dict[tuple[str, str], _Playlist] = {}

    def _fresh(self, learner_id: str, level: str) -> _Playlist | None:
        """Return the live playlist, dropping it if it expired. Call with the lock held."""
        key = (learner_id, level)
        playlist = self._lists.get(key)
        if playlist is None:
            return None
        if self._clock() >= playlist.expires_at:
            del self._lists[key]
            return None
        return playlist

    def push(self, learner_id: str, level: str, lesson_ids: list[str]) -> int:
        """Append ids to the end of the playlist (RPUSH). Returns the new length."""
        with self._lock:
            playlist = self._fresh(learner_id, level)
            if playlist is None:
                playlist = _Playlist(expires_at=self._clock() + self._ttl)
                self._lists[(learner_id, level)] = playlist
            playlist.items.extend(lesson_ids)
            return len(playlist.items)

    def pop(self, learner_id: str, level: str) -> str | None:
        """Take the first id out (LPOP). None when the playlist is empty or expired."""
        with self._lock:
            playlist = self._fresh(learner_id, level)
            if playlist is None or not playlist.items:
                return None
            return playlist.items.popleft()

    def length(self, learner_id: str, level: str) -> int:
        with self._lock:
            playlist = self._fresh(learner_id, level)
            return len(playlist.items) if playlist else 0


class RefillLocks:
    """At most one refill per learner and level at a time. Redis form: SET lock NX EX 60."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._held: set[tuple[str, str]] = set()

    def try_acquire(self, learner_id: str, level: str) -> bool:
        with self._lock:
            key = (learner_id, level)
            if key in self._held:
                return False
            self._held.add(key)
            return True

    def release(self, learner_id: str, level: str) -> None:
        with self._lock:
            self._held.discard((learner_id, level))
