"""Phase 9: the playlist pop is atomic (no lesson served twice), and an expired playlist is gone."""

from concurrent.futures import ThreadPoolExecutor

from app.playlist import PlaylistStore, RefillLocks


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_pop_takes_the_first_item_out_in_order():
    store = PlaylistStore(ttl_seconds=60)
    assert store.push("asha", "beginner", ["L-001", "L-002"]) == 2
    assert store.pop("asha", "beginner") == "L-001"
    assert store.length("asha", "beginner") == 1
    assert store.pop("asha", "beginner") == "L-002"
    assert store.pop("asha", "beginner") is None  # empty: the caller takes the cold path


def test_concurrent_pops_never_return_the_same_lesson_twice():
    store = PlaylistStore(ttl_seconds=60)
    ids = [f"L-{n:03d}" for n in range(200)]
    store.push("asha", "beginner", ids)
    with ThreadPoolExecutor(max_workers=16) as pool:
        served = [x for x in pool.map(lambda _: store.pop("asha", "beginner"), range(400)) if x]
    assert sorted(served) == sorted(ids)
    assert len(served) == len(set(served)) == 200


def test_playlists_are_separate_per_learner_and_level():
    store = PlaylistStore(ttl_seconds=60)
    store.push("asha", "beginner", ["L-001"])
    assert store.pop("ravi", "beginner") is None
    assert store.pop("asha", "advanced") is None  # a level change starts from an empty playlist


def test_an_expired_playlist_is_dropped_as_a_whole():
    clock = FakeClock()
    store = PlaylistStore(ttl_seconds=10, clock=clock)
    store.push("asha", "beginner", ["L-001", "L-002"])
    clock.now = 10.0
    assert store.pop("asha", "beginner") is None
    assert store.length("asha", "beginner") == 0


def test_refill_lock_allows_one_refill_per_learner_and_level():
    locks = RefillLocks()
    assert locks.try_acquire("asha", "beginner") is True
    assert locks.try_acquire("asha", "beginner") is False
    locks.release("asha", "beginner")
    assert locks.try_acquire("asha", "beginner") is True
