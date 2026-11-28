"""Least privilege: a node writes only the keys it owns, and a scoped view shows only the keys it may read."""

import pytest

from app.claims.access import DATA_ACCESS, OWNED_FIELDS, SHARED_KEYS, enforce_writes, scoped_view, write_update


def test_a_node_cannot_write_another_nodes_key():
    with pytest.raises(PermissionError, match="intake may not write"):
        write_update("intake", {"category": "dental", "doc": {}})


def test_shared_keys_are_allowed_from_any_node():
    update = {"status": "escalated", "escalation": {"node": "intake"}, "audit": []}
    assert write_update("intake", update) is update
    assert {"audit", "status", "escalation"} == set(SHARED_KEYS)


def test_enforce_writes_passes_an_owned_update_and_refuses_another():
    ok = enforce_writes("intake", lambda state, config: {"category": "dental"})
    assert ok({}, None) == {"category": "dental"}
    bad = enforce_writes("intake", lambda state, config: {"payable": {}})
    with pytest.raises(PermissionError):
        bad({}, None)


def test_scoped_view_hides_keys_the_node_may_not_read():
    state = {"claim": {"claim_id": "C-1"}, "doc": {"items": []}, "proposal": {}, "category": "dental",
             "approval": {"action": "uphold"}, "audit": []}
    view = scoped_view(state, "flag_fraud")
    assert set(view) == {"claim", "doc", "category", "proposal"}


def test_every_node_with_writes_has_a_read_list():
    assert set(OWNED_FIELDS) <= set(DATA_ACCESS)


def test_only_proposal_and_fraud_have_two_writers():
    writers: dict[str, list[str]] = {}
    for node, keys in OWNED_FIELDS.items():
        for key in keys:
            writers.setdefault(key, []).append(node)
    shared = {key: nodes for key, nodes in writers.items() if len(nodes) > 1}
    assert shared == {"proposal": ["calculate_payable", "flag_fraud"], "fraud": ["flag_fraud", "fraud_debate"]}
