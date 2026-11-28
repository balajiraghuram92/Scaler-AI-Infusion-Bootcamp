"""Adaptive curation: the warm path (pop a ready lesson), the cold path (rule-based query) and refills.

The request path never calls the LLM. pick_session pops from the playlist, or runs one cheap SQL query
on the cold path. A refill runs later, as a background task: the LLM orders a candidate pool, the
result is validated, and a rule-based order is the fallback when the LLM or its checks fail.
"""

import asyncio
import logging
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import sessionmaker

from app import repository_learning as rl
from app.counters import Counters
from app.generator import text_of
from app.lesson_service import LessonService
from app.llm_gateway import AllProvidersDown
from app.playlist import PlaylistStore, RefillLocks
from app.sequencer import PlaylistRejected, build_sequence_prompt, rule_based_order, validate_playlist

logger = logging.getLogger(__name__)
RECENT_EXCLUDE = 20  # the cold path skips lessons in the learner's last 20 events
HISTORY_CONTEXT = 50  # the sequencing prompt sees the last 50 lesson ids
POOL_SIZE = 200  # candidates offered to the sequencer per refill


@dataclass(frozen=True)
class SessionPick:
    session_id: str
    path: str  # "warm" (from the playlist) or "cold" (rule-based query)
    lesson_id: str


class AdaptiveService:
    def __init__(
        self,
        sf: sessionmaker,
        lessons: LessonService,
        gateway: Any,  # LlmGateway, or any object with ainvoke(prompt, task=...)
        playlists: PlaylistStore,
        locks: RefillLocks,
        *,
        refill_below: int,
        min_items: int,
        max_items: int,
        counters: Counters | None = None,
    ) -> None:
        self.sf = sf
        self.lessons = lessons
        self.gateway = gateway
        self.playlists = playlists
        self.locks = locks
        self.refill_below = refill_below
        self.min_items = min_items
        self.max_items = max_items
        self.counters = counters or Counters()

    async def pick_session(self, learner_id: str, level: str) -> SessionPick | None:
        while True:  # pop until a lesson that is still approved comes out, or the playlist is empty
            lesson_id = self.playlists.pop(learner_id, level)
            if lesson_id is None:
                break
            if await self.lessons.approved_version(lesson_id, level) is not None:
                self.counters.incr("sessions_warm")
                return SessionPick(str(uuid.uuid4()), "warm", lesson_id)
            self.counters.incr("playlist_stale_dropped")
        found = await asyncio.to_thread(
            rl.cold_candidates, self.sf, learner_id, level, RECENT_EXCLUDE, 1
        )
        if not found:
            self.counters.incr("sessions_none")
            return None
        self.counters.incr("sessions_cold")
        return SessionPick(str(uuid.uuid4()), "cold", found[0])

    def needs_refill(self, learner_id: str, level: str) -> bool:
        return self.playlists.length(learner_id, level) < self.refill_below

    async def refill_if_low(self, learner_id: str, level: str) -> str:
        if not self.needs_refill(learner_id, level):
            return "not_needed"
        return await self.refill(learner_id, level)

    async def refill(self, learner_id: str, level: str) -> str:
        """Returns the source of the new playlist: llm or rule_based, or busy, or empty."""
        if not self.locks.try_acquire(learner_id, level):
            self.counters.incr("refill_busy")
            return "busy"
        try:
            pool = await asyncio.to_thread(rl.refill_candidates, self.sf, learner_id, level, POOL_SIZE)
            if not pool:
                return "empty"
            history = await asyncio.to_thread(rl.recent_lesson_ids, self.sf, learner_id, HISTORY_CONTEXT)
            ids, source = await self._sequence(level, pool, history)
            self.playlists.push(learner_id, level, ids)
            self.counters.incr(f"refill_{source}")
            return source
        finally:
            self.locks.release(learner_id, level)

    async def _sequence(self, level: str, pool: list, history: list[str]) -> tuple[list[str], str]:
        candidate_ids = [c.lesson_id for c in pool]
        try:
            msg = await self.gateway.ainvoke(build_sequence_prompt(level, pool, history), task="sequencing")
            ids = validate_playlist(text_of(msg), candidate_ids, self.min_items, self.max_items)
            return ids, "llm"
        except (PlaylistRejected, AllProvidersDown) as exc:
            logger.warning("sequencer fallback: %s", exc)
        except Exception:
            logger.exception("sequencer failed unexpectedly; using rule-based order")
        return rule_based_order(pool, history)[: self.max_items], "rule_based"

    async def scan(self, pairs: list[tuple[str, str]]) -> int:
        """The five-minute safety scan: refill any listed (learner, level) whose playlist is low."""
        refilled = 0
        for learner_id, level in pairs:
            if await self.refill_if_low(learner_id, level) in ("llm", "rule_based"):
                refilled += 1
        return refilled
