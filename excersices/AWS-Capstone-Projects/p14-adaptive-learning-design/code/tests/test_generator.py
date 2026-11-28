"""Generation: strict JSON parsing, nothing stored on bad output (but still charged), and the batch job."""

from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.batch import run_batch
from app.cost_cap import DailyCostCap, Pricing
from app.generator import VariantGenerator, parse_generated_lesson
from app.models import LessonVariant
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


async def test_batch_generates_each_lesson_once(sf):
    seed_catalogue(sf)
    cap = DailyCostCap(sf, cap_paise=10_000)
    llm = CountingFakeLLM(responses=[lesson_json(BODY)])
    generator = VariantGenerator(sf, llm, cap, PRICING, "fake-model", 600)
    first = await run_batch(sf, generator, "beginner")
    assert (first.generated, first.skipped, first.failed) == (3, 0, 0)
    second = await run_batch(sf, generator, "beginner")
    assert (second.generated, second.skipped) == (0, 3)
