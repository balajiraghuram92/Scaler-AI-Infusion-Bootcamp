"""Pass 2 (small-model draft scan) and pass 3 (big-model batch score) interfaces, with deterministic fakes."""

import hashlib
from collections.abc import Mapping, Sequence
from typing import Protocol

from bots.localizer.models import BatchItem, ScanResult, SourceString

# PATCH-POINT LZ2-a: LLM judge rubric goes here (AI chunk)


class DraftScanner(Protocol):
    """Pass 2: score one draft 1-5 with issues and an optional correction."""

    engine: str

    def scan(self, source: SourceString, draft: str, locale: str) -> ScanResult: ...


class BatchScorer(Protocol):
    """Pass 3: score many items at once (score only, no rewrite). Returns {key: score}."""

    engine: str

    def score_many(self, items: Sequence[BatchItem]) -> dict[str, int]: ...


class FakeDraftScanner:
    """Offline pass-2 fake: a fixed default score with optional per-key overrides."""

    engine = "fake-small-model"

    def __init__(self, default_score: int = 4, overrides: Mapping[str, int] | None = None) -> None:
        self._default = default_score
        self._overrides = dict(overrides or {})

    def scan(self, source: SourceString, draft: str, locale: str) -> ScanResult:
        return ScanResult(score=self._overrides.get(source.key, self._default), issues=[], correction=None)


class FakeBatchScorer:
    """Offline pass-3 fake: a stable score in 3..5 derived from the key, with optional overrides."""

    engine = "fake-big-model"

    def __init__(self, overrides: Mapping[str, int] | None = None) -> None:
        self._overrides = dict(overrides or {})

    def score_many(self, items: Sequence[BatchItem]) -> dict[str, int]:
        return {item.key: self._overrides.get(item.key, _stable_score(item.key)) for item in items}


def _stable_score(key: str) -> int:
    """Deterministic 3..5 from the key, so tests are reproducible across runs."""
    return 3 + hashlib.sha256(key.encode("utf-8")).digest()[0] % 3
