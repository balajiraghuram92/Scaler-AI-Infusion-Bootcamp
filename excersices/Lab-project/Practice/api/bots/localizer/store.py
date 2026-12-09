"""PostgreSQL-backed ItemResult repository for localizer + InMemory fake for offline tests."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime, timezone
from typing import Any, Protocol

from sqlalchemy import DateTime, Engine, Integer, String, Text, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from bots.localizer.models import ItemResult
from bots.localizer.pipeline import pass_score


class Base(DeclarativeBase):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ItemResultRow(Base):
    """Persisted per-string localization state and audit trail."""

    __tablename__ = "localizer_items"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    thread_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    item_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    locale: Mapped[str] = mapped_column(String(16), nullable=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False)
    pass3_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    return_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    item_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


def create_schema(engine: Engine) -> None:
    Base.metadata.create_all(engine)


class LocalizerStore(Protocol):
    """Repository interface for saving and listing ItemResult rows scoped by user_id."""

    def save_items(self, *, user_id: str, thread_id: str, items: Sequence[ItemResult]) -> int: ...

    def list_items(self, user_id: str, *, locale: str | None = None) -> list[ItemResult]: ...


class InMemoryLocalizerStore:
    """In-memory ItemResult repository for offline tests."""

    def __init__(self) -> None:
        self.rows: list[tuple[str, str, ItemResult]] = []

    def save_items(self, *, user_id: str, thread_id: str, items: Sequence[ItemResult]) -> int:
        saved = 0
        for item in items:
            self.rows.append((user_id, thread_id, item.model_copy(deep=True)))
            saved += 1
        return saved

    def list_items(self, user_id: str, *, locale: str | None = None) -> list[ItemResult]:
        out: list[ItemResult] = []
        for uid, _tid, item in self.rows:
            if uid != user_id:
                continue
            if locale is not None and item.locale != locale:
                continue
            out.append(item.model_copy(deep=True))
        return out


class PostgresLocalizerStore:
    """SQLAlchemy 2.0 PostgreSQL repository for `ItemResult` rows."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def save_items(self, *, user_id: str, thread_id: str, items: Sequence[ItemResult]) -> int:
        if not items:
            return 0
        with self._sessions() as session:
            for item in items:
                session.add(
                    ItemResultRow(
                        id=uuid.uuid4().hex,
                        user_id=user_id,
                        thread_id=thread_id,
                        item_key=item.source.key,
                        locale=item.locale,
                        state=item.state.value,
                        pass3_score=pass_score(item, 3),
                        return_reason=item.return_reason,
                        item_json=item.model_dump(mode="json"),
                    )
                )
            session.commit()
        return len(items)

    def list_items(self, user_id: str, *, locale: str | None = None) -> list[ItemResult]:
        stmt = select(ItemResultRow).where(ItemResultRow.user_id == user_id)
        if locale is not None:
            stmt = stmt.where(ItemResultRow.locale == locale)
        stmt = stmt.order_by(ItemResultRow.created_at.desc())
        with self._sessions() as session:
            rows = session.scalars(stmt).all()
        return [ItemResult.model_validate(row.item_json) for row in rows]
