"""Review: reviewer allow-list, idempotent repeats, and 409 on a conflicting decision."""

from tests.helpers import REVIEWER_HEADERS, publish


async def test_non_reviewer_is_forbidden(client):
    response = await client.get("/reviews/pending", headers={"X-Reviewer-Id": "someone-else"})
    assert response.status_code == 403


async def test_repeat_decision_is_idempotent(client):
    variant_id = await publish(client, "L-003", "advanced")  # publish() approves once
    response = await client.post(
        f"/reviews/{variant_id}",
        headers=REVIEWER_HEADERS,
        json={"decision": "approved", "reason": "double click"},
    )
    assert response.status_code == 200
    assert response.json() == {"variant_id": variant_id, "status": "approved", "changed": False}


async def test_conflicting_decision_is_409(client):
    variant_id = await publish(client, "L-003", "advanced")
    response = await client.post(
        f"/reviews/{variant_id}",
        headers=REVIEWER_HEADERS,
        json={"decision": "rejected", "reason": "changed my mind"},
    )
    assert response.status_code == 409


async def test_unknown_variant_is_404(client):
    response = await client.post(
        "/reviews/99999", headers=REVIEWER_HEADERS, json={"decision": "approved"}
    )
    assert response.status_code == 404
