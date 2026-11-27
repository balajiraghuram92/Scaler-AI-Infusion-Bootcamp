"""Reranker interface: both rerankers take the same inputs and return the top_n chunks, best first.

- CrossEncoderReranker: a cross-encoder reads (question, chunk) together and returns one score per pair. The scorer is
  a plain callable, so a local model (for example a sentence-transformers cross-encoder) plugs in later. Offline tests
  pass a fake scorer. The live model and its latency are not measured (DESIGN section 12).
- The LLM reranker in rerank.py scores batches of chunks through the model. Pattern 10 accepts either one.
"""

from collections.abc import Callable, Sequence
from typing import Protocol

from app.schemas import Chunk

ScorePairs = Callable[[list[tuple[str, str]]], list[float]]


class Reranker(Protocol):
    def rank(self, question: str, chunks: Sequence[Chunk], top_n: int) -> list[Chunk]: ...


class CrossEncoderReranker:
    def __init__(self, score_pairs: ScorePairs) -> None:
        self.score_pairs = score_pairs

    def rank(self, question: str, chunks: Sequence[Chunk], top_n: int) -> list[Chunk]:
        if top_n < 1:
            raise ValueError("top_n must be at least 1")
        if not chunks:
            return []
        scores = self.score_pairs([(question, chunk.text) for chunk in chunks])
        if len(scores) != len(chunks):
            raise ValueError(f"scorer returned {len(scores)} scores for {len(chunks)} chunks")
        order = sorted(range(len(chunks)), key=lambda i: (-scores[i], i))  # ties keep the original order
        return [chunks[i] for i in order[:top_n]]
