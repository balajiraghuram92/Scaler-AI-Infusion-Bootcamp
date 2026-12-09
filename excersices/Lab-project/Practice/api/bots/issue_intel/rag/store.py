"""PostgreSQL + pgvector + TSVECTOR corpus store and InMemory test fake (no SQLite/Chroma/FAISS)."""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from typing import Any, Protocol

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Boolean, Computed, Engine, String, Text, delete, func, select
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from bots.issue_intel.rag.schemas import CorpusRecord, Scope, ScoredRecord

EMBED_DIM = 768
BOT_AUTHORS = frozenset({"issue-intel-bot", "acme-backport-bot"})
_TOKEN_RE = re.compile(r"[a-z0-9_]+")
_STOP = frozenset(
    {"a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "with", "and", "or", "is", "are", "be", "it"}
)


def tokenize(text: str) -> list[str]:
    return [tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in _STOP]


def hash_embed(text: str, dim: int = EMBED_DIM) -> list[float]:
    """Deterministic unit-norm bag-of-tokens embedding for offline tests (never used for live LLM calls)."""
    vec = [0.0] * dim
    tokens = tokenize(text)
    if not tokens:
        vec[0] = 1.0
        return vec
    for tok in tokens:
        digest = hashlib.sha256(tok.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec))
    return [v / norm for v in vec] if norm > 0 else vec


class HashEmbeddings:
    """Offline Embeddings adapter implementing `embed_documents` and `embed_query`."""

    def __init__(self, dim: int = EMBED_DIM) -> None:
        self.dim = dim

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [hash_embed(t, self.dim) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return hash_embed(text, self.dim)


def should_skip_bot_record(record: CorpusRecord) -> bool:
    """Prevent webhook/ingest loops by dropping comments authored by the bot itself."""
    return record.is_bot_comment or record.author.lower() in BOT_AUTHORS


def validate_record_policy(record: CorpusRecord) -> None:
    """Enforce that restricted records are stored as summaries only."""
    if record.scope == "restricted" and not record.summary_only:
        raise ValueError(f"restricted record {record.record_id!r} must have summary_only=True")


class CorpusStore(Protocol):
    """Storage interface satisfied by `InMemoryCorpusStore` and `PostgresCorpusStore`."""

    def ingest(
        self,
        records: Sequence[CorpusRecord],
        vectors: Sequence[list[float]],
        embedding_model: str,
    ) -> int: ...

    def vector_search(
        self,
        vector: list[float],
        k: int,
        allowed_scopes: frozenset[Scope] | Iterable[str],
        embedding_model: str,
    ) -> list[ScoredRecord]: ...

    def keyword_search(
        self,
        query: str,
        k: int,
        allowed_scopes: frozenset[Scope] | Iterable[str],
    ) -> list[ScoredRecord]: ...

    def get_by_ids(
        self,
        record_ids: Sequence[str],
        allowed_scopes: frozenset[Scope] | Iterable[str],
    ) -> list[CorpusRecord]: ...


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class InMemoryCorpusStore:
    """Pure-Python scope-filtered hybrid store for offline unit tests."""

    def __init__(self, dim: int = EMBED_DIM) -> None:
        self._dim = dim
        self._rows: dict[str, tuple[CorpusRecord, list[float], str]] = {}

    def ingest(
        self,
        records: Sequence[CorpusRecord],
        vectors: Sequence[list[float]],
        embedding_model: str,
    ) -> int:
        if len(records) != len(vectors):
            raise ValueError("records and vectors must have the same length")
        ingested = 0
        for rec, vec in zip(records, vectors, strict=True):
            if should_skip_bot_record(rec):
                continue
            validate_record_policy(rec)
            if len(vec) != self._dim:
                raise ValueError(f"vector has {len(vec)} dims, expected {self._dim}")
            self._rows[rec.record_id] = (rec, list(vec), embedding_model)
            ingested += 1
        return ingested

    def _visible(self, allowed_scopes: Iterable[str]) -> list[tuple[CorpusRecord, list[float], str]]:
        allowed = set(allowed_scopes)
        if not allowed:
            return []
        return [row for row in self._rows.values() if row[0].scope in allowed]

    def vector_search(
        self,
        vector: list[float],
        k: int,
        allowed_scopes: frozenset[Scope] | Iterable[str],
        embedding_model: str,
    ) -> list[ScoredRecord]:
        hits = [
            ScoredRecord(record=rec, score=_cosine(vector, stored))
            for rec, stored, model in self._visible(allowed_scopes)
            if model == embedding_model
        ]
        hits.sort(key=lambda h: (-h.score, h.record.record_id))
        return hits[:k]

    def keyword_search(
        self,
        query: str,
        k: int,
        allowed_scopes: frozenset[Scope] | Iterable[str],
    ) -> list[ScoredRecord]:
        visible = [rec for rec, _, _ in self._visible(allowed_scopes)]
        if not visible:
            return []
        q_terms = set(tokenize(query))
        tfs = [Counter(tokenize(f"{r.record_id} {r.title} {r.text}")) for r in visible]
        lengths = [sum(tf.values()) for tf in tfs]
        avg_len = sum(lengths) / len(lengths) if lengths else 1.0
        df: Counter[str] = Counter()
        for tf in tfs:
            df.update(tf.keys())
        n = len(visible)
        k1, b = 1.5, 0.75
        hits: list[ScoredRecord] = []
        for rec, tf, length in zip(visible, tfs, lengths, strict=True):
            score = 0.0
            norm = k1 * (1 - b + b * length / avg_len) if avg_len else k1
            for term in q_terms:
                f = tf.get(term, 0)
                if f:
                    idf = math.log((n - df[term] + 0.5) / (df[term] + 0.5) + 1.0)
                    score += idf * f * (k1 + 1) / (f + norm)
            if score > 0:
                hits.append(ScoredRecord(record=rec, score=score))
        hits.sort(key=lambda h: (-h.score, h.record.record_id))
        return hits[:k]

    def get_by_ids(
        self,
        record_ids: Sequence[str],
        allowed_scopes: frozenset[Scope] | Iterable[str],
    ) -> list[CorpusRecord]:
        allowed = set(allowed_scopes)
        out: list[CorpusRecord] = []
        for rid in record_ids:
            row = self._rows.get(rid)
            if row is not None and row[0].scope in allowed:
                out.append(row[0])
        return out


class Base(DeclarativeBase):
    pass


class CorpusRow(Base):
    """PostgreSQL + pgvector + TSVECTOR row for issue-intelligence RAG."""

    __tablename__ = "issue_intel_corpus"

    record_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    scope: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    summary_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    links: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    author: Mapped[str] = mapped_column(String(64), nullable=False, default="engineer")
    sha: Mapped[str | None] = mapped_column(String(64), nullable=True)
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBED_DIM), nullable=False)
    tsv: Mapped[Any] = mapped_column(
        TSVECTOR,
        Computed("to_tsvector('english', title || ' ' || text)", persisted=True),
    )


def create_schema(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(sql_text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)


def _to_record(row: CorpusRow) -> CorpusRecord:
    return CorpusRecord(
        record_id=row.record_id,
        source_kind=row.source_kind,  # type: ignore[arg-type]
        title=row.title,
        text=row.text,
        scope=row.scope,  # type: ignore[arg-type]
        summary_only=row.summary_only,
        links=list(row.links),
        author=row.author,
        is_bot_comment=False,
        sha=row.sha,
    )


def _or_tsquery(query: str) -> str:
    words = re.findall(r"[a-z0-9_]+", query.lower())
    return " | ".join(words) if words else "issue"


class PostgresCorpusStore:
    """PostgreSQL + pgvector cosine + TSVECTOR store with pre-scoring scope ACL filter."""

    def __init__(self, session_factory: sessionmaker[Session], dim: int = EMBED_DIM) -> None:
        if dim != EMBED_DIM:
            raise ValueError(f"dim {dim} does not match {EMBED_DIM}")
        self._sessions = session_factory
        self._dim = dim

    def ingest(
        self,
        records: Sequence[CorpusRecord],
        vectors: Sequence[list[float]],
        embedding_model: str,
    ) -> int:
        if len(records) != len(vectors):
            raise ValueError("records and vectors must have the same length")
        ingested = 0
        with self._sessions() as session:
            for rec, vec in zip(records, vectors, strict=True):
                if should_skip_bot_record(rec):
                    continue
                validate_record_policy(rec)
                if len(vec) != self._dim:
                    raise ValueError(f"vector has {len(vec)} dims, expected {self._dim}")
                session.execute(delete(CorpusRow).where(CorpusRow.record_id == rec.record_id))
                session.add(
                    CorpusRow(
                        record_id=rec.record_id,
                        source_kind=rec.source_kind,
                        title=rec.title,
                        text=rec.text,
                        scope=rec.scope,
                        summary_only=rec.summary_only,
                        links=list(rec.links),
                        author=rec.author,
                        sha=rec.sha,
                        embedding_model=embedding_model,
                        embedding=list(vec),
                    )
                )
                ingested += 1
            session.commit()
        return ingested

    def vector_search(
        self,
        vector: list[float],
        k: int,
        allowed_scopes: frozenset[Scope] | Iterable[str],
        embedding_model: str,
    ) -> list[ScoredRecord]:
        scopes = sorted(set(allowed_scopes))
        if not scopes:
            return []
        dist = CorpusRow.embedding.cosine_distance(vector)
        stmt = (
            select(CorpusRow, dist)
            .where(CorpusRow.scope.in_(scopes), CorpusRow.embedding_model == embedding_model)
            .order_by(dist)
            .limit(k)
        )
        with self._sessions() as session:
            rows = session.execute(stmt).all()
        return [ScoredRecord(record=_to_record(row), score=1.0 - float(d)) for row, d in rows]

    def keyword_search(
        self,
        query: str,
        k: int,
        allowed_scopes: frozenset[Scope] | Iterable[str],
    ) -> list[ScoredRecord]:
        scopes = sorted(set(allowed_scopes))
        if not scopes:
            return []
        ts_q = func.to_tsquery("english", _or_tsquery(query))
        rank = func.ts_rank(CorpusRow.tsv, ts_q)
        stmt = (
            select(CorpusRow, rank)
            .where(CorpusRow.scope.in_(scopes), CorpusRow.tsv.op("@@")(ts_q))
            .order_by(rank.desc())
            .limit(k)
        )
        with self._sessions() as session:
            rows = session.execute(stmt).all()
        return [ScoredRecord(record=_to_record(row), score=float(score)) for row, score in rows]

    def get_by_ids(
        self,
        record_ids: Sequence[str],
        allowed_scopes: frozenset[Scope] | Iterable[str],
    ) -> list[CorpusRecord]:
        scopes = sorted(set(allowed_scopes))
        if not scopes or not record_ids:
            return []
        stmt = select(CorpusRow).where(CorpusRow.record_id.in_(list(record_ids)), CorpusRow.scope.in_(scopes))
        with self._sessions() as session:
            rows = session.scalars(stmt).all()
        by_id = {row.record_id: _to_record(row) for row in rows}
        return [by_id[rid] for rid in record_ids if rid in by_id]
