"""Shared test data and API helpers. Content enters through the public API, not by direct SQL writes.

Phase 1 needs seed_catalogue and the constants. The other helpers import later-phase code inside
their bodies, so this module always collects.
"""

import json
from pathlib import Path

from sqlalchemy.orm import sessionmaker

from app.models import Concept, Learner, Lesson

FIXTURES = Path(__file__).parent / "fixtures"
REVIEWER_ID = "reviewer-meera"
REVIEWER_HEADERS = {"X-Reviewer-Id": REVIEWER_ID}
BODY = (
    "Adding fractions: find a common denominator, rewrite each fraction with it, "
    "then add the numerators. Example: 1/2 + 1/3 = 3/6 + 2/6 = 5/6."
)


def seed_catalogue(session_factory: sessionmaker) -> None:
    catalog = json.loads((FIXTURES / "catalog.json").read_text(encoding="utf-8"))
    learners = json.loads((FIXTURES / "learners.json").read_text(encoding="utf-8"))["learners"]
    with session_factory() as s, s.begin():
        s.add_all(Concept(**row) for row in catalog["concepts"])
        s.add_all(Lesson(**row) for row in catalog["lessons"])
        s.add_all(Learner(**row) for row in learners)


def seed_quiz(session_factory: sessionmaker) -> None:
    """Phase 10: the quiz items with their answer keys. Call after seed_catalogue."""
    from app.models import QuizQuestion

    items = json.loads((FIXTURES / "quiz.json").read_text(encoding="utf-8"))["questions"]
    with session_factory() as s, s.begin():
        s.add_all(
            QuizQuestion(
                question_id=i["question_id"],
                lesson_id=i["lesson_id"],
                level=i["level"],
                prompt=i["prompt"],
                choices_json=json.dumps(i["choices"]),
                answer=i["answer"],
            )
            for i in items
        )


async def generate_pending(container, lesson_id: str, level: str) -> int:
    """Phase 4: make one pending variant through the generator (the same path the batch job uses)."""
    return await container.generator.generate(lesson_id, level)


async def publish(client, lesson_id: str, level: str) -> int:
    """Trigger generation, then approve the pending variant through the review API. Returns variant_id."""
    first = await client.get(f"/lessons/{lesson_id}", params={"level": level})
    assert first.status_code == 202, first.text
    pending = await client.get("/reviews/pending", headers=REVIEWER_HEADERS)
    match = next(p for p in pending.json() if p["lesson_id"] == lesson_id and p["level"] == level)
    decided = await client.post(
        f"/reviews/{match['variant_id']}",
        headers=REVIEWER_HEADERS,
        json={"decision": "approved", "reason": "checked in test"},
    )
    assert decided.status_code == 200, decided.text
    return match["variant_id"]
