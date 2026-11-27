"""Serving logic: read-through caches, single-flight generation on a miss, next-lesson scan.

Only approved content leaves this module. A miss with no approved version returns 'pending_review'
(a variant exists or was just generated, and waits for a reviewer) or 'unavailable' (the daily cap
is reached, or generation failed). A rejected variant is never served; the next miss makes a new version.
"""

import asyncio
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.orm import sessionmaker

from app import repository
from app.cache import ReadThroughCache
from app.config import Settings
from app.cost_cap import DailyCapExceeded
from app.domain import LessonNotFound
from app.generator import VariantGenerator
from app.schemas import LessonOut, NextLessonOut

logger = logging.getLogger(__name__)
NEXT_SCAN_LIMIT = 20


@dataclass(frozen=True)
class ServeResult:
    state: str  # ready | pending_review | unavailable
    lesson: LessonOut | None = None


def _pointer_or_404(sf: sessionmaker, lesson_id: str, level: str) -> int | None:
    if repository.get_lesson_brief(sf, lesson_id) is None:
        raise LessonNotFound(lesson_id)  # raised, so it is not cached
    return repository.latest_approved_version(sf, lesson_id, level)


class LessonService:
    def __init__(
        self,
        sf: sessionmaker,
        generator: VariantGenerator,
        settings: Settings,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.sf = sf
        self.generator = generator
        self.pointers: ReadThroughCache[int | None] = ReadThroughCache(settings.pointer_ttl_seconds, clock)
        self.contents: ReadThroughCache[LessonOut] = ReadThroughCache(settings.content_ttl_seconds, clock)
        self.outcomes: ReadThroughCache[str] = ReadThroughCache(settings.outcome_ttl_seconds, clock)

    async def approved_version(self, lesson_id: str, level: str) -> int | None:
        return await self.pointers.get_or_load(
            (lesson_id, level),
            lambda: asyncio.to_thread(_pointer_or_404, self.sf, lesson_id, level),
        )

    async def get_lesson(self, lesson_id: str, level: str) -> ServeResult:
        version = await self.approved_version(lesson_id, level)
        if version is None:
            return ServeResult(await self._ensure_in_review(lesson_id, level))
        lesson = await self.contents.get_or_load(
            (lesson_id, level, version),
            lambda: asyncio.to_thread(repository.load_approved, self.sf, lesson_id, level, version),
        )
        return ServeResult("ready", lesson)

    async def _ensure_in_review(self, lesson_id: str, level: str) -> str:
        async def generate_once() -> str:
            if await asyncio.to_thread(repository.has_open_variant, self.sf, lesson_id, level):
                return "pending_review"
            try:
                await self.generator.generate(lesson_id, level)
            except DailyCapExceeded:
                logger.warning("daily LLM cap reached; %s/%s unavailable", lesson_id, level)
                return "unavailable"
            except Exception:  # bad LLM output, provider down, or a DB race; never serve unreviewed text
                logger.exception("generation failed for %s/%s", lesson_id, level)
                return "unavailable"
            return "pending_review"

        # One outcome per key for outcome_ttl_seconds: concurrent misses in this process share one generation (DESIGN section 12, item 7).
        return await self.outcomes.get_or_load((lesson_id, level), generate_once)

    async def next_lesson(self, learner_id: str, level: str) -> NextLessonOut | None:
        candidates = await asyncio.to_thread(
            repository.next_candidates, self.sf, learner_id, NEXT_SCAN_LIMIT
        )
        for lesson in candidates:
            if await self.approved_version(lesson.lesson_id, level) is not None:
                return NextLessonOut(lesson_id=lesson.lesson_id, title=lesson.title, level=level)
        return None

    def invalidate(self, lesson_id: str, level: str) -> None:
        """Called after a review decision in this process. Other replicas catch up within the pointer TTL."""
        self.pointers.invalidate((lesson_id, level))
        self.outcomes.invalidate((lesson_id, level))
