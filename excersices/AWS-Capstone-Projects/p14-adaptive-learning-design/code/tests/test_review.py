"""Review: allow-list, idempotent repeats, 409 on conflict, batch decisions, detail and edit-as-new-version."""

from tests.helpers import REVIEWER_HEADERS, generate_pending, publish


async def test_non_reviewer_is_forbidden(client):
    response = await client.get("/reviews/pending", headers={"X-Reviewer-Id": "someone-else"})
    assert response.status_code == 403


async def test_repeat_decision_is_idempotent(client, container):
    variant_id = await generate_pending(container, "L-003", "advanced")
    first = await client.post(f"/reviews/{variant_id}", headers=REVIEWER_HEADERS, json={"decision": "approved"})
    assert first.status_code == 200
    response = await client.post(
        f"/reviews/{variant_id}",
        headers=REVIEWER_HEADERS,
        json={"decision": "approved", "reason": "double click"},
    )
    assert response.status_code == 200
    assert response.json() == {"variant_id": variant_id, "status": "approved", "changed": False}


async def test_conflicting_decision_is_409(client, container):
    variant_id = await generate_pending(container, "L-003", "advanced")
    await client.post(f"/reviews/{variant_id}", headers=REVIEWER_HEADERS, json={"decision": "approved"})
    response = await client.post(
        f"/reviews/{variant_id}",
        headers=REVIEWER_HEADERS,
        json={"decision": "rejected", "reason": "changed my mind"},
    )
    assert response.status_code == 409


async def test_unknown_variant_is_404(client):
    response = await client.post("/reviews/99999", headers=REVIEWER_HEADERS, json={"decision": "approved"})
    assert response.status_code == 404


async def test_batch_decision_reports_changed_unchanged_and_conflicts(client, container):
    a = await generate_pending(container, "L-001", "beginner")
    b = await generate_pending(container, "L-002", "beginner")
    await client.post(f"/reviews/{b}", headers=REVIEWER_HEADERS, json={"decision": "rejected"})
    response = await client.post(
        "/reviews/batch",
        headers=REVIEWER_HEADERS,
        json={"variant_ids": [a, b, 99999], "decision": "approved"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body == {"updated": 1, "unchanged": [], "conflicts": [b], "missing": [99999]}


async def test_detail_and_edit_create_a_new_pending_version(client, container):
    original = await generate_pending(container, "L-003", "beginner")
    detail = await client.get(f"/reviews/{original}", headers=REVIEWER_HEADERS)
    assert detail.status_code == 200 and detail.json()["status"] == "pending_review"
    edited = await client.patch(
        f"/reviews/{original}",
        headers=REVIEWER_HEADERS,
        json={"body_md": "Comparing fractions: convert both to a common denominator, then compare numerators."},
    )
    assert edited.status_code == 200
    body = edited.json()
    assert body["superseded_id"] == original and body["variant_id"] != original
    old = (await client.get(f"/reviews/{original}", headers=REVIEWER_HEADERS)).json()
    assert old["status"] == "rejected"  # the old text is kept, never edited in place
    again = await client.patch(
        f"/reviews/{original}",
        headers=REVIEWER_HEADERS,
        json={"body_md": "A second edit of a variant that is no longer pending must be refused here."},
    )
    assert again.status_code == 409
