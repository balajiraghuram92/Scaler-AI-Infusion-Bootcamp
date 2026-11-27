"""Semantic cache: a hit needs the same scope and a close enough question; scope is never shared."""

import pytest

from app.answer.cache import CacheScope, SemanticCache, index_version

HR = CacheScope("pinecrest", frozenset({"public", "hr"}), index_version(["c1", "c2"]))
PUBLIC = CacheScope("pinecrest", frozenset({"public"}), index_version(["c1", "c2"]))
NEAR = [1.0, 0.0]
CLOSE = [0.99, 0.141]  # cosine about 0.99 with NEAR: above 0.92
FAR = [0.0, 1.0]  # cosine 0 with NEAR


def test_same_scope_and_a_close_question_is_a_hit() -> None:
    cache = SemanticCache()
    cache.put(HR, NEAR, "Band L5 is covered [S1].")
    assert cache.get(HR, CLOSE) == "Band L5 is covered [S1]."


def test_a_different_question_is_a_miss() -> None:
    cache = SemanticCache()
    cache.put(HR, NEAR, "Band L5 is covered [S1].")
    assert cache.get(HR, FAR) is None


def test_an_employee_answer_is_never_served_to_a_public_caller() -> None:
    cache = SemanticCache()
    cache.put(HR, NEAR, "Band L5 is confidential [S1].")
    assert cache.get(PUBLIC, NEAR) is None


def test_editing_a_document_changes_the_index_version_and_misses() -> None:
    cache = SemanticCache()
    cache.put(PUBLIC, NEAR, "Returns are 30 days [S1].")
    edited = CacheScope("pinecrest", frozenset({"public"}), index_version(["c1", "c2", "c3"]))
    assert cache.get(edited, NEAR) is None


def test_tenants_do_not_share_entries() -> None:
    cache = SemanticCache()
    cache.put(PUBLIC, NEAR, "Pinecrest answer [S1].")
    rival = CacheScope("rival", PUBLIC.groups, PUBLIC.index_version)
    assert cache.get(rival, NEAR) is None


def test_index_version_ignores_order_and_changes_with_content() -> None:
    assert index_version(["b", "a"]) == index_version(["a", "b"])
    assert index_version(["a", "b"]) != index_version(["a", "b", "c"])


def test_each_scope_is_bounded_and_the_oldest_entry_goes_first() -> None:
    cache = SemanticCache(max_per_scope=2)
    cache.put(PUBLIC, NEAR, "first [S1].")
    cache.put(PUBLIC, FAR, "second [S1].")
    cache.put(PUBLIC, [0.0, -1.0], "third [S1].")
    assert cache.get(PUBLIC, NEAR) is None  # the first entry was evicted
    assert cache.get(PUBLIC, [0.0, -1.0]) == "third [S1]."


@pytest.mark.parametrize("threshold", [0.0, 1.5])
def test_threshold_must_be_between_zero_and_one(threshold: float) -> None:
    with pytest.raises(ValueError):
        SemanticCache(threshold=threshold)
