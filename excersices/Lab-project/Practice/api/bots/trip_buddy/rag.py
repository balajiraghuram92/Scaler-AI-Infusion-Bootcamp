import os
import re
import uuid
from typing import Any
import httpx
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy import Computed,ForeignKey, func, select, text
from sqlalchemy.orm import Mapped, mapped_column

from core.users import Base, SessionLocal
from core.llminfo import get_embeddings

EMBED_DIM = 768
RRF_K = 60

class TravelTip(Base):
    __tablename__ = "travel_tips"

    doc_id:Mapped[str] = mapped_column(primary_key=True)
    place_id:Mapped[str | None] = mapped_column(ForeignKey("places.place_id") ,nullable=True)
    topic:Mapped[str] = mapped_column(nullable=False)
    content:Mapped[str] = mapped_column(nullable=False)
    embedding :Mapped[list[float] | None] = mapped_column(Vector(EMBED_DIM), nullable=True)
    tsv:Mapped[Any] = mapped_column(
        TSVECTOR, 
        Computed("to_tsvector('english', content)", persisted=True)
    )

class UserMemory(Base):
    __tablename__ = "user_memories"

    memory_id : Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")        
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id"), nullable=False)
    content:Mapped[str] = mapped_column(nullable=False)
    embedding :Mapped[list[float]] = mapped_column(Vector(EMBED_DIM))


def embed_texts(texts: list[str]) -> list[list[float]]:
    return get_embeddings(dimensions=EMBED_DIM).embed_documents(texts)

def _or_query(query: str) -> str:
    words = re.findall(r"[a-z0-9]+", query.lower())
    return " | ".join(words) if words else "trip"

def index_unembedded_trips() ->int:
     """Extract any travel_tips rows from Postgres where embedding IS NULL,
    vectorize them via Azure OpenAI, and write the vectors back to Postgres.
    """
     with SessionLocal() as db:
        pending = db.scalars(
             select(TravelTip).where(TravelTip.embedding.is_(None))).all()
        if not pending:
             return 0

        inputs = [
             f"{t.topic} ({t.place_id or 'general'}): {t.content}" for t in pending
         ]

        vectors = embed_texts(inputs)
        for tip, vec in zip(pending, vectors):
            tip.embedding = vec
        db.commit()
        return len(pending)

def search_travel_tips(
        query:str,
        place_id: str | None = None,
        k: int = 3,
)-> list[dict[str, Any]]:
    index_unembedded_trips()
    q_vec = embed_texts([query])[0]

    with SessionLocal() as db:
        by_vector = db.scalars(
            select(TravelTip)
            .where(TravelTip.embedding.is_not(None))
            .order_by(TravelTip.embedding.cosine_distance(q_vec))
            .limit(10)
        ).all()

        ts_query = func.to_tsquery("english", _or_query(query))
        by_keyword = db.scalars(
            select(TravelTip)
            .where(TravelTip.tsv.op("@@")(ts_query))
            .order_by(func.ts_rank(TravelTip.tsv, ts_query).desc())
            .limit(10)
        ).all()

        scores:dict[str, float] = {}
        tips: dict[str, TravelTip] = {}
        for ranking in (by_vector, by_keyword):
            for rank, tip in enumerate(ranking, start = 1):
                scores[tip.doc_id] = scores.get(tip.doc_id, 0.0) + 1/(RRF_K + rank)
                tips[tip.doc_id] = tip

        if place_id:
            for doc_id,tip in tips.items():
                if tip.place_id == place_id:
                    scores[doc_id] += 0.02

        best = sorted(scores, key=lambda d: scores[d], reverse=True)[:k]
        return [
            {"doc_id": d, "topic": tips[d].topic, "content": tips[d].content}
            for d in best
        ]


def search_user_memories(
        user_id:uuid.UUID,
        query:str,
        k:int = 2,
) -> list[str]:
    if not query.strip():
        return[]
    q_vec = embed_texts([query])[0]
    with SessionLocal() as db:
        rows = db.scalars(
            select(UserMemory)
            .where(UserMemory.user_id == user_id)
            .order_by(UserMemory.embedding .cosine_distance(q_vec))
            .limit(k)
        ).all()
        return [ m.content for m in rows ]


def save_user_memory(user_id: uuid.UUID, content:str) -> None:
    vec = embed_texts([content])[0]
    with SessionLocal() as db:
        db.add(UserMemory(user_id=user_id, content=content, embedding=vec))
        db.commit()