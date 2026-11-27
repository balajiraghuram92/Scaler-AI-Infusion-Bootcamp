"""GET /lessons: approved content only, cache hit and miss, and the generation stampede."""

import asyncio

from tests.fakes import CountingFakeLLM, lesson_json
from tests.helpers import BODY, REVIEWER_HEADERS, publish

LEVEL = {"level": "beginner"}


async def test_unapproved_variant_is_never_served(client, fake_llm: CountingFakeLLM):
    first = await client.get("/lessons/L-001", params=LEVEL)
    assert first.status_code == 202
    assert first.json() == {"state": "pending_review", "lesson_id": "L-001", "level": "beginner"}
    assert BODY not in first.text

    pending = (await client.get("/reviews/pending", headers=REVIEWER_HEADERS)).json()
    assert len(pending) == 1
    rejected = await client.post(
        f"/reviews/{pending[0]['variant_id']}",
        headers=REVIEWER_HEADERS,
        json={"decision": "rejected", "reason": "too vague"},
    )
    assert rejected.status_code == 200

    after = await client.get("/lessons/L-001", params=LEVEL)
    assert after.status_code == 202  # the rejected text is not served
    assert BODY not in after.text
    assert fake_llm.calls == 2  # a new version was requested after the rejection


async def test_approved_variant_is_served_and_cached(client, container):
    await publish(client, "L-001", "beginner")
    first = await client.get("/lessons/L-001", params=LEVEL)
    second = await client.get("/lessons/L-001", params=LEVEL)
    assert first.status_code == second.status_code == 200
    body = first.json()
    assert body["version"] == 1
    assert body["title"] == "Adding fractions"
    assert body["body_md"] == BODY
    contents = container.lesson_service.contents
    assert contents.misses == 1  # first 200 read loads from the DB
    assert contents.hits == 1  # second read is served from the cache


async def test_generation_stampede(client, container, fake_llm: CountingFakeLLM):
    # fake_llm.delay (0.05 s, set in conftest) keeps the first generation in flight while the others arrive.
    responses = await asyncio.gather(
        *(client.get("/lessons/L-002", params=LEVEL) for _ in range(20))
    )
    assert {r.status_code for r in responses} == {202}
    assert fake_llm.calls == 1  # 20 concurrent misses, one generation
    outcomes = container.lesson_service.outcomes
    assert (outcomes.misses, outcomes.hits) == (1, 19)  # the other 19 read the first call's outcome
    pending = (await client.get("/reviews/pending", headers=REVIEWER_HEADERS)).json()
    assert [p["lesson_id"] for p in pending] == ["L-002"]


async def test_unknown_lesson_is_404(client):
    response = await client.get("/lessons/L-999", params=LEVEL)
    assert response.status_code == 404


async def test_unknown_level_is_422(client):
    response = await client.get("/lessons/L-001", params={"level": "expert"})
    assert response.status_code == 422


async def test_reads_return_503_when_the_cap_is_reached(tmp_path):
    from app.config import Settings
    from app.container import build_container
    from app.main import create_app
    from tests.fakes import CountingFakeLLM
    from tests.helpers import seed_catalogue, REVIEWER_ID
    import httpx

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
