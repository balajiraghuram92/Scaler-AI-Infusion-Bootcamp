"""Pass 3 plumbing: word-bounded chunking and an in-memory simulation of an asynchronous Global Batch queue."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol

from bots.localizer.models import BatchItem
from bots.localizer.scoring import BatchScorer


class BatchStatus(StrEnum):
    """Job states, in the order a real Global Batch job moves through them."""

    VALIDATING = "validating"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class BatchQueue(Protocol):
    """Submit a chunk, poll until completed, then collect the scores."""

    engine: str

    def submit(self, chunk: Sequence[BatchItem]) -> str: ...

    def poll(self, job_id: str) -> BatchStatus: ...

    def collect(self, job_id: str) -> dict[str, int]: ...


CJK_LANGUAGES = frozenset({"ja", "zh", "ko"})


def word_count(text: str, locale: str) -> int:
    """Budget unit for a text in the given locale.

    Latin-script locales: whitespace tokens. CJK locales have no spaces between words, so count
    non-space characters divided by two, rounded up (a rough proxy for words).
    """
    if locale.split("-")[0].lower() in CJK_LANGUAGES:
        return (sum(1 for ch in text if not ch.isspace()) + 1) // 2
    return len(text.split())


def _words(item: BatchItem) -> int:
    """Budget weight of one item: its source text, counted in the source locale."""
    return word_count(item.source, item.source_locale)


def _chunk_words(chunk: Sequence[BatchItem]) -> int:
    return sum(_words(item) for item in chunk)


def chunk_by_words(
    items: Sequence[BatchItem],
    min_words: int = 10_000,
    max_words: int = 50_000,
) -> list[list[BatchItem]]:
    """Greedy chunks of at most max_words, then rebalance a short tail so it reaches min_words when possible.

    Greedy packing alone can leave a tiny last chunk, and merging it back never fits (if it did not fit
    before, it cannot fit now), so the last two chunks are re-split at the best cut point instead.
    A single item larger than max_words is kept alone (it cannot be split), so callers see a chunk over budget.
    """
    if max_words <= 0 or min_words < 0 or min_words > max_words:
        raise ValueError("need 0 <= min_words <= max_words and max_words > 0")

    chunks: list[list[BatchItem]] = []
    current: list[BatchItem] = []
    words = 0
    for item in items:
        weight = _words(item)
        if current and words + weight > max_words:
            chunks.append(current)
            current, words = [], 0
        current.append(item)
        words += weight
    if current:
        chunks.append(current)

    if len(chunks) >= 2 and _chunk_words(chunks[-1]) < min_words:
        combined = chunks[-2] + chunks[-1]
        # largest prefix that fits the budget while leaving at least min_words for the tail
        limit = min(max_words, _chunk_words(combined) - min_words)
        cut, running = 0, 0
        for idx, item in enumerate(combined[:-1], start=1):
            running += _words(item)
            if running > limit:
                break
            cut = idx
        if cut >= 1:
            chunks[-2:] = [combined[:cut], combined[cut:]]
    return chunks


@dataclass
class _Job:
    items: list[BatchItem]
    polls: int = 0
    status: BatchStatus = BatchStatus.VALIDATING
    scores: dict[str, int] | None = field(default=None)


class SimulatedBatchQueue:
    """In-memory stand-in for a Global Batch job. Status advances one step per poll; scores come from the injected scorer."""

    engine = "simulated-global-batch"

    def __init__(self, scorer: BatchScorer, polls_to_complete: int = 3) -> None:
        if polls_to_complete < 2:
            raise ValueError("a job needs at least 2 polls (validating, then completed)")
        self._scorer = scorer
        self._polls_to_complete = polls_to_complete
        self._jobs: dict[str, _Job] = {}

    def submit(self, chunk: Sequence[BatchItem]) -> str:
        if not chunk:
            raise ValueError("cannot submit an empty chunk")
        job_id = f"batch-{len(self._jobs) + 1:04d}"
        self._jobs[job_id] = _Job(items=list(chunk))
        return job_id

    def poll(self, job_id: str) -> BatchStatus:
        job = self._job(job_id)
        if job.status is BatchStatus.COMPLETED:
            return job.status
        job.polls += 1
        if job.polls >= self._polls_to_complete:
            job.status = BatchStatus.COMPLETED
        elif job.polls == 1:
            job.status = BatchStatus.VALIDATING
        else:
            job.status = BatchStatus.IN_PROGRESS
        return job.status

    def collect(self, job_id: str) -> dict[str, int]:
        job = self._job(job_id)
        if job.status is not BatchStatus.COMPLETED:
            raise RuntimeError(f"{job_id} is {job.status.value}, not completed")
        if job.scores is None:
            job.scores = self._scorer.score_many(job.items)
        return dict(job.scores)

    def _job(self, job_id: str) -> _Job:
        if job_id not in self._jobs:
            raise KeyError(f"unknown batch job {job_id!r}")
        return self._jobs[job_id]
