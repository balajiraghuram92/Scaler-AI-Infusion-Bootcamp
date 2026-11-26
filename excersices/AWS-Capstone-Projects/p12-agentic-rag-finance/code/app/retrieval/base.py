"""Interfaces. Patterns depend only on Retriever; the store behind it can be swapped (in-memory now, pgvector later)."""

from typing import Protocol

from app.config import RETRIEVAL_K
from app.schemas import Chunk, RetrievedChunk


class ChunkStore(Protocol):
    def add(self, chunks: list[Chunk], vectors: list[list[float]]) -> None: ...

    def keyword_search(
        self, query: str, k: int, domains: set[str] | None = None
    ) -> list[tuple[Chunk, float]]: ...

    def vector_search(
        self, query_vec: list[float], k: int, domains: set[str] | None = None
    ) -> list[tuple[Chunk, float]]: ...

    def domains(self) -> list[str]: ...


class Retriever(Protocol):
    def retrieve(
        self, query: str, k: int = RETRIEVAL_K, domains: set[str] | None = None
    ) -> list[RetrievedChunk]: ...

    def domains(self) -> list[str]: ...
