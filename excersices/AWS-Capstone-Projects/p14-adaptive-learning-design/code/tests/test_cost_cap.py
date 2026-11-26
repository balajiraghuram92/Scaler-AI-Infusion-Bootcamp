"""Daily LLM cap: reserve and settle, day rollover, and generation blocked before any LLM call."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal

import httpx
import pytest

from app import repository
from app.config import Settings
from app.container import build_container
from app.cost_cap import DailyCapExceeded, DailyCostCap, Pricing, cost_paise, estimate_tokens
from app.generator import VariantGenerator, build_prompt
from app.main import create_app
from tests.fakes import CountingFakeLLM, lesson_json
from tests.helpers import BODY, REVIEWER_ID, seed_catalogue

DAY = date(2026, 11, 26)
PRICING = Pricing(Decimal("9"), Decimal("44"))


def test_reserve_blocks_past_the_cap(sf):
    cap = DailyCostCap(sf, cap_paise=100, today=lambda: DAY)
    assert cap.reserve(60).paise == 60
    with pytest.raises(DailyCapExceeded):
        cap.reserve(60)  # 60 + 60 would pass 100


def test_settle_releases_the_reservation(sf):
    cap = DailyCostCap(sf, cap_paise=100, today=lambda: DAY)
    reservation = cap.reserve(60)
    cap.settle(reservation, actual_paise=10)
    assert cap.totals() == (10, 0)
    cap.reserve(60)  # 10 spent + 60 fits in 100


def test_cap_resets_on_a_new_day(sf):
    days = [DAY]
    cap = DailyCostCap(sf, cap_paise=100, today=lambda: days[0])
    cap.settle(cap.reserve(90), actual_paise=90)
    days[0] = date(2026, 11, 27)
    cap.reserve(90)  # a new day has a new budget


def test_cost_paise_rounds_up():
    assert cost_paise(1, 0, PRICING) == 1  # 0.009 paise rounds up to 1
    assert cost_paise(900, 600, PRICING) == 35  # 34.5 paise rounds up to 35


async def test_generation_is_blocked_before_any_llm_call(sf):
    seed_catalogue(sf)
    llm = CountingFakeLLM(responses=[lesson_json(BODY)])
    generator = VariantGenerator(
        sf, llm, DailyCostCap(sf, cap_paise=1), PRICING, "fake-model", 600
    )
    with pytest.raises(DailyCapExceeded):
        await generator.generate("L-001", "beginner")
    assert llm.calls == 0


async def test_reads_return_503_when_the_cap_is_reached(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'capped.db'}",
        llm_model="fake-model",
        daily_cap_paise=1,
        reviewer_ids=frozenset({REVIEWER_ID}),
    )
    llm = CountingFakeLLM(responses=[lesson_json(BODY)])
    built = build_container(settings, llm=llm)
    seed_catalogue(built.session_factory)
    try:
        transport = httpx.ASGITransport(app=create_app(built))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/lessons/L-001", params={"level": "beginner"})
        assert response.status_code == 503
        assert llm.calls == 0
    finally:
        built.engine.dispose()


def _try_reserve(cap: DailyCostCap, paise: int) -> bool:
    try:
        cap.reserve(paise)
        return True
    except DailyCapExceeded:
        return False


def test_concurrent_reserves_do_not_overshoot(sf):
    cap = DailyCostCap(sf, cap_paise=100, today=lambda: DAY)
    with ThreadPoolExecutor(max_workers=10) as pool:
        outcomes = list(pool.map(lambda _: _try_reserve(cap, 60), range(10)))
    assert outcomes.count(True) == 1  # only one 60-paise reservation fits in 100
    assert cap.totals() == (0, 60)


async def test_reservation_is_held_during_the_call_and_settled_to_actual(sf):
    seed_catalogue(sf)
    cap = DailyCostCap(sf, cap_paise=10_000, today=lambda: DAY)
    seen: list[tuple[int, int]] = []

    class ProbeLLM(CountingFakeLLM):
        def _call(self, messages, stop=None, run_manager=None, **kwargs):  # type: ignore[override]
            seen.append(cap.totals())  # what the cap holds while the call is in flight
            return super()._call(messages, stop=stop, run_manager=run_manager, **kwargs)

    generator = VariantGenerator(
        sf, ProbeLLM(responses=[lesson_json(BODY)]), cap, PRICING, "fake-model", 600
    )
    prompt = build_prompt(repository.get_lesson_brief(sf, "L-001"), "beginner")
    await generator.generate("L-001", "beginner")
    actual = cost_paise(estimate_tokens(prompt), estimate_tokens(lesson_json(BODY)), PRICING)
    assert seen == [(0, generator.estimate_paise(prompt))]  # reserved at the worst case before the call
    assert cap.totals() == (actual, 0)  # settled to the actual cost, reservation released


async def test_failed_call_settles_at_worst_case_and_releases_the_reservation(sf):
    seed_catalogue(sf)
    cap = DailyCostCap(sf, cap_paise=10_000, today=lambda: DAY)

    class TimeoutLLM(CountingFakeLLM):
        def _call(self, messages, stop=None, run_manager=None, **kwargs):  # type: ignore[override]
            self.calls += 1
            raise TimeoutError("fake provider timed out")

    llm = TimeoutLLM(responses=[lesson_json(BODY)])
    generator = VariantGenerator(sf, llm, cap, PRICING, "fake-model", 600)
    prompt = build_prompt(repository.get_lesson_brief(sf, "L-001"), "beginner")
    with pytest.raises(TimeoutError):
        await generator.generate("L-001", "beginner")
    assert llm.calls == 1
    # charged at the worst case, because the call raised; the reservation is released
    assert cap.totals() == (generator.estimate_paise(prompt), 0)
