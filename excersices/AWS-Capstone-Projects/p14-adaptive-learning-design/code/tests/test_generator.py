"""Generation: strict JSON parsing, nothing stored on bad output (but still charged), and the batch job."""

from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.batch import run_batch
from app.cost_cap import DailyCostCap, Pricing
from app.generator import VariantGenerator, parse_generated_lesson
from app.models import Learner, Lesson, LessonVariant
from tests.fakes import CountingFakeLLM, lesson_json
from tests.helpers import BODY, seed_catalogue

PRICING = Pricing(Decimal("9"), Decimal("44"))


def test_fenced_json_is_accepted():
    raw = "```json\n" + lesson_json(BODY) + "\n```"
    assert parse_generated_lesson(raw).body_md == BODY


def test_missing_field_is_rejected():
    with pytest.raises(ValueError):
        parse_generated_lesson('{"text": "not the agreed shape"}')


async def test_bad_json_writes_nothing_and_is_charged(sf):
    seed_catalogue(sf)
    cap = DailyCostCap(sf, cap_paise=10_000)
    llm = CountingFakeLLM(responses=["not json at all"])
    generator = VariantGenerator(sf, llm, cap, PRICING, "fake-model", 600)
    with pytest.raises(ValueError):
        await generator.generate("L-001", "beginner")
    with sf() as s:
        assert s.scalar(select(func.count()).select_from(LessonVariant)) == 0
    spent, reserved = cap.totals()
    assert spent > 0 and reserved == 0  # the call happened, so it is charged; the reservation is released


async def test_batch_generates_each_lesson_once(container):
    first = await run_batch(container, "beginner")
    assert (first.generated, first.skipped, first.failed) == (3, 0, 0)
    second = await run_batch(container, "beginner")
    assert (second.generated, second.skipped) == (0, 3)


def test_seed_and_unique_version_key(sf):
    seed_catalogue(sf)
    with sf() as s:
        assert s.scalar(select(func.count()).select_from(Lesson)) == 3
        assert s.scalar(select(func.count()).select_from(Learner)) == 2
    variant = {
        "lesson_id": "L-001",
        "level": "beginner",
        "version": 1,
        "status": "pending_review",
        "body_md": BODY,
        "model_name": "fake-model",
        "input_tokens": 1,
        "output_tokens": 1,
        "cost_paise": 1,
    }
    with sf() as s, s.begin():
        s.add(LessonVariant(**variant))
    with pytest.raises(IntegrityError):
        with sf() as s, s.begin():
            s.add(LessonVariant(**variant))  # same (lesson_id, level, version) again
