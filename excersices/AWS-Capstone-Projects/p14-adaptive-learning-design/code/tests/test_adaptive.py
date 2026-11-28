"""Phase 9: the sequencer's checks, the rule-based fallback, the warm and cold paths, and refills."""

import pytest

from app.adaptive import AdaptiveService
from app.llm_gateway import LlmGateway, Provider
from app.playlist import PlaylistStore, RefillLocks
from app.resilience import CircuitBreaker
from app.sequencer import PlaylistRejected, rule_based_order, validate_playlist
from tests.fakes import ScriptedToolLLM, script
from tests.helpers import publish

CANDIDATES = ["L-001", "L-002", "L-003"]


def test_validator_accepts_a_good_reply():
    assert validate_playlist('{"lesson_ids": ["L-002", "L-001"]}', CANDIDATES, 1, 3) == ["L-002", "L-001"]


@pytest.mark.parametrize(
    "reply, reason",
    [
        ("not json", "not JSON"),
        ('{"lesson_ids": "L-001"}', "list of strings"),
        ('{"lesson_ids": ["L-001", "L-001"]}', "duplicate"),
        ('{"lesson_ids": ["L-001", "L-999999"]}', "candidate pool"),  # an invented id is rejected, never repaired
        ('{"lesson_ids": []}', "expected 1 to 3"),
    ],
)
def test_validator_rejects_bad_replies(reply, reason):
    with pytest.raises(PlaylistRejected, match=reason):
        validate_playlist(reply, CANDIDATES, 1, 3)


def test_rule_based_order_puts_unseen_lessons_first():
    from app.domain import LessonBrief

    pool = [LessonBrief(c, c, "", i) for i, c in enumerate(CANDIDATES)]
    assert rule_based_order(pool, ["L-001"]) == ["L-002", "L-003", "L-001"]


def _adaptive(container, reply: str | None, playlist=None):
    """An adaptive service over the same database, with a scripted sequencer."""
    messages = script(reply) if reply is not None else script("not json at all")
    llm = ScriptedToolLLM(messages=messages)
    gateway = LlmGateway(
        {"primary": Provider("primary", llm, CircuitBreaker())}, attempts=1, base_seconds=0.0
    )
    return AdaptiveService(
        container.session_factory,
        container.lesson_service,
        gateway,
        playlist or PlaylistStore(3600),
        RefillLocks(),
        refill_below=1,
        min_items=1,
        max_items=3,
    )


async def test_refill_uses_the_llm_order_when_it_passes_the_checks(client, container):
    await publish(client, "L-001", "beginner")
    await publish(client, "L-002", "beginner")
    service = _adaptive(container, '{"lesson_ids": ["L-002", "L-001"]}')
    assert await service.refill("asha", "beginner") == "llm"
    assert service.playlists.pop("asha", "beginner") == "L-002"


async def test_refill_falls_back_to_rules_when_the_reply_is_rejected(client, container):
    await publish(client, "L-001", "beginner")
    await publish(client, "L-002", "beginner")
    service = _adaptive(container, '{"lesson_ids": ["L-777"]}')
    assert await service.refill("asha", "beginner") == "rule_based"
    assert service.playlists.pop("asha", "beginner") == "L-001"  # unseen lessons in catalogue order


async def test_a_refill_already_running_is_not_started_twice(client, container):
    await publish(client, "L-001", "beginner")
    service = _adaptive(container, '{"lesson_ids": ["L-001"]}')
    assert service.locks.try_acquire("asha", "beginner") is True
    assert await service.refill("asha", "beginner") == "busy"


async def test_refill_if_low_does_nothing_when_the_playlist_is_full_enough(client, container):
    await publish(client, "L-001", "beginner")
    playlist = PlaylistStore(3600)
    playlist.push("asha", "beginner", ["L-001"])
    service = _adaptive(container, '{"lesson_ids": ["L-001"]}', playlist=playlist)
    assert await service.refill_if_low("asha", "beginner") == "not_needed"


async def test_warm_path_serves_from_the_playlist_and_cold_path_without_one(client, container):
    await publish(client, "L-001", "beginner")
    await publish(client, "L-002", "beginner")
    container.adaptive.playlists.push("learner-asha", "beginner", ["L-002"])  # the X-User-Id, not a short name
    first = await client.post("/me/lesson-sessions", headers={"X-User-Id": "learner-asha"})
    assert first.status_code == 201
    assert first.json()["path"] == "warm" and first.json()["lesson_id"] == "L-002"
    # Asha's first request queued a background refill, so her next session is warm too. The cold path is
    # checked with a learner who has no playlist: Ravi (intermediate), with one approved intermediate lesson.
    await publish(client, "L-001", "intermediate")
    cold = await client.post("/me/lesson-sessions", headers={"X-User-Id": "learner-ravi"})
    assert cold.status_code == 201
    assert cold.json()["path"] == "cold" and cold.json()["lesson_id"] == "L-001"


async def test_a_completed_lesson_schedules_a_refill_in_the_background(client, container):
    await publish(client, "L-001", "beginner")
    await publish(client, "L-002", "beginner")
    response = await client.post(
        "/progress",
        headers={"X-User-Id": "learner-asha"},
        json={"lesson_id": "L-001", "event_type": "completed", "score": 90},
    )
    assert response.status_code == 201
    # the background refill ran before the response finished. The fake LLM returns lesson text, not a
    # playlist, so the rule-based fallback fills it with the one lesson not yet completed.
    assert container.adaptive.playlists.length("learner-asha", "beginner") == 1
    assert container.adaptive.playlists.pop("learner-asha", "beginner") == "L-002"
