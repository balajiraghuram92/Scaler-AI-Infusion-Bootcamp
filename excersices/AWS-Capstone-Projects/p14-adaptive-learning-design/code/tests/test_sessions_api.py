"""Phase 9 over HTTP: no approved lesson gives 404, and a session never includes an answer or raw content."""

from tests.helpers import publish


async def test_no_approved_lesson_gives_404(client):
    response = await client.post("/me/lesson-sessions", headers={"X-User-Id": "learner-asha"})
    assert response.status_code == 404


async def test_session_response_has_no_answer_fields(client):
    await publish(client, "L-001", "beginner")
    response = await client.post("/me/lesson-sessions", headers={"X-User-Id": "learner-asha"})
    assert response.status_code == 201
    assert "answer" not in response.text and "body_md" not in response.text
