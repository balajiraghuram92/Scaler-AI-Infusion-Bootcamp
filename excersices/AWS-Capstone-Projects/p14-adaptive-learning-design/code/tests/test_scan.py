"""The five-minute safety scan: AdaptiveService.scan(). Offline only: fake sessions, fake LLM, no network.

Only refills that produced a playlist ("llm" or "rule_based") are counted. "not_needed", "busy" and
"empty" are not. Every (learner, level) pair in the list is checked, in order.
"""

import pytest

from app.adaptive import AdaptiveService
from app.playlist import PlaylistStore, RefillLocks


class _ScriptedRefill:
    """Stands in for refill_if_low: returns the scripted outcome per pair and records the calls."""

    def __init__(self, outcomes: dict[tuple[str, str], str]) -> None:
        self.outcomes = outcomes
        self.calls: list[tuple[str, str]] = []

    async def __call__(self, learner_id: str, level: str) -> str:
        self.calls.append((learner_id, level))
        return self.outcomes[(learner_id, level)]


def _service(sf, playlists: PlaylistStore | None = None) -> AdaptiveService:
    # The lesson service and gateway are unused unless a refill reaches the sequencer, which these tests
    # never do: the catalogue is empty, or the playlist is already full.
    return AdaptiveService(
        sf,
        None,  # type: ignore[arg-type]
        None,  # type: ignore[arg-type]
        playlists or PlaylistStore(3600),
        RefillLocks(),
        refill_below=1,
        min_items=1,
        max_items=3,
    )


async def test_scan_of_no_pairs_refills_nothing(sf):
    assert await _service(sf).scan([]) == 0


async def test_scan_counts_only_refills_that_produced_a_playlist(sf, monkeypatch):
    service = _service(sf)
    pairs = [("asha", "beginner"), ("ravi", "intermediate"), ("meera", "beginner"), ("john", "advanced")]
    fake = _ScriptedRefill(
        {
            ("asha", "beginner"): "llm",
            ("ravi", "intermediate"): "rule_based",
            ("meera", "beginner"): "busy",
            ("john", "advanced"): "empty",
        }
    )
    monkeypatch.setattr(service, "refill_if_low", fake)

    assert await service.scan(pairs) == 2
    assert fake.calls == pairs  # every pair is checked, in the order given


async def test_scan_counts_nothing_when_every_playlist_is_full_enough(sf, monkeypatch):
    service = _service(sf)
    monkeypatch.setattr(service, "refill_if_low", _ScriptedRefill({("asha", "beginner"): "not_needed"}))
    assert await service.scan([("asha", "beginner")]) == 0


async def test_scan_with_a_full_playlist_and_an_empty_catalogue_touches_no_refill(sf):
    # Real refill path, no fakes for the outcome: Asha's playlist already has one lesson (refill_below=1),
    # so refill_if_low returns "not_needed" and scan counts nothing. Ravi has an empty playlist and the
    # catalogue has no approved lessons, so his refill returns "empty" and scan still counts nothing.
    playlists = PlaylistStore(3600)
    playlists.push("asha", "beginner", ["L-001"])
    service = _service(sf, playlists)

    assert await service.scan([("asha", "beginner"), ("ravi", "beginner")]) == 0
    assert playlists.length("asha", "beginner") == 1  # the full playlist was left alone
    assert playlists.length("ravi", "beginner") == 0  # nothing was pushed


@pytest.mark.parametrize("outcome", ["llm", "rule_based"])
async def test_scan_counts_each_successful_source_once(sf, monkeypatch, outcome):
    service = _service(sf)
    monkeypatch.setattr(service, "refill_if_low", _ScriptedRefill({("asha", "beginner"): outcome}))
    assert await service.scan([("asha", "beginner")]) == 1
