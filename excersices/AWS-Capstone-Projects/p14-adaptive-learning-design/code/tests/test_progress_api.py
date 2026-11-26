"""Progress and next-lesson: one learner's events never affect another learner."""

from sqlalchemy import select

from app.models import ProgressEvent
from tests.helpers import publish

ASHA = {"X-User-Id": "learner-asha"}
RAVI = {"X-User-Id": "learner-ravi"}


async def test_progress_is_isolated_between_learners(client, container):
    await publish(client, "L-001", "beginner")
    await publish(client, "L-002", "beginner")
    await publish(client, "L-001", "intermediate")

    before = await client.get("/me/next-lesson", headers=ASHA)
    assert before.json()["lesson_id"] == "L-001"

    created = await client.post(
        "/progress", headers=ASHA, json={"lesson_id": "L-001", "event_type": "completed", "score": 90}
    )
    assert created.status_code == 201

    asha_next = await client.get("/me/next-lesson", headers=ASHA)
    assert asha_next.json()["lesson_id"] == "L-002"
    ravi_next = await client.get("/me/next-lesson", headers=RAVI)
    assert ravi_next.json()["lesson_id"] == "L-001"  # Asha's completion does not move Ravi

    with container.session_factory() as s:
        ravi_events = s.scalars(
            select(ProgressEvent).where(ProgressEvent.learner_id == "learner-ravi")
        ).all()
    assert ravi_events == []


async def test_progress_requires_the_user_header(client):
    response = await client.post(
        "/progress", json={"lesson_id": "L-001", "event_type": "started"}
    )
    assert response.status_code == 422


async def test_body_cannot_name_the_learner(client):
    response = await client.post(
        "/progress",
        headers=ASHA,
        json={"lesson_id": "L-001", "event_type": "started", "learner_id": "learner-ravi"},
    )
    assert response.status_code == 422  # extra fields are forbidden; identity is the header only


async def test_unknown_learner_is_401(client):
    response = await client.post(
        "/progress",
        headers={"X-User-Id": "learner-ghost"},
        json={"lesson_id": "L-001", "event_type": "started"},
    )
    assert response.status_code == 401


async def test_unknown_lesson_is_404(client):
    response = await client.post(
        "/progress", headers=ASHA, json={"lesson_id": "L-999", "event_type": "started"}
    )
    assert response.status_code == 404
