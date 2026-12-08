"""Episodic memory: notes stay with their user_id, and the newest notes come back in order."""

import pytest

from bots.finance_agent.memory.store import InMemoryEpisodicStore


def test_two_users_are_isolated():
    store = InMemoryEpisodicStore()
    store.put("user-a", "A: BHLX stance HOLD")
    store.put("user-b", "B: BHLX stance SELL")
    assert store.recent("user-a") == ["A: BHLX stance HOLD"]
    assert store.recent("user-b") == ["B: BHLX stance SELL"]
    assert store.recent("user-c") == []


def test_put_appends_and_recent_returns_the_latest_in_order():
    store = InMemoryEpisodicStore()
    for i in range(4):
        store.put("user-a", f"note {i}")
    assert store.recent("user-a", limit=2) == ["note 2", "note 3"]
    assert store.recent("user-a", limit=0) == []


def test_blank_user_id_is_rejected():
    store = InMemoryEpisodicStore()
    with pytest.raises(ValueError, match="user_id is required"):
        store.put("", "note")
    with pytest.raises(ValueError, match="user_id is required"):
        store.recent("")


def test_only_the_newest_notes_are_kept_per_user():
    store = InMemoryEpisodicStore(max_notes=3)
    for i in range(5):
        store.put("user-a", f"note {i}")
    assert store.recent("user-a", limit=10) == ["note 2", "note 3", "note 4"]


def test_max_notes_must_be_positive():
    with pytest.raises(ValueError, match="max_notes"):
        InMemoryEpisodicStore(max_notes=0)
