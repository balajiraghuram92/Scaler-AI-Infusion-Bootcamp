"""PostgreSQL-only SQLAlchemy 2.0 store for NPS runs and callbacks, plus `RunStore` Protocol."""

import uuid
from datetime import datetime, timezone
from typing import Any, Protocol

from sqlalchemy import JSON, Boolean, DateTime, Engine, ForeignKey, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


class NpsRun(Base):
    __tablename__ = "nps_runs"

    run_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True)
    thread_id: Mapped[str] = mapped_column(String(128))
    settings: Mapped[dict[str, Any]] = mapped_column(JSON)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON)
    alert_level: Mapped[str] = mapped_column(String(8))
    brief: Mapped[str] = mapped_column(Text)
    fact_check_passed: Mapped[bool] = mapped_column(Boolean)
    approval_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class NpsCallback(Base):
    __tablename__ = "nps_callbacks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("nps_runs.run_id"), index=True)
    response_id: Mapped[str] = mapped_column(String(32))
    product: Mapped[str] = mapped_column(String(64))
    annual_revenue_inr: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), default="queued")
    approved_by: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class RunStore(Protocol):
    """Repository interface for persisting approved NPS runs and querying per-user runs."""

    def persist_run(
        self,
        *,
        user_id: str,
        thread_id: str,
        run: dict[str, Any],
        callbacks: list[dict[str, Any]],
    ) -> str: ...

    def list_runs(self, user_id: str) -> list[dict[str, Any]]: ...


class PostgresRunStore:
    """PostgreSQL-backed `RunStore` using SQLAlchemy 2.0 sessions."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self.session_factory = session_factory

    def persist_run(
        self,
        *,
        user_id: str,
        thread_id: str,
        run: dict[str, Any],
        callbacks: list[dict[str, Any]],
    ) -> str:
        return persist_run(
            self.session_factory,
            user_id=user_id,
            thread_id=thread_id,
            run=run,
            callbacks=callbacks,
        )

    def list_runs(self, user_id: str) -> list[dict[str, Any]]:
        return list_runs(self.session_factory, user_id)


def make_engine(url: str) -> Engine:
    """Create a PostgreSQL SQLAlchemy engine; reject non-PostgreSQL URLs immediately."""
    if not url.startswith(("postgresql://", "postgresql+psycopg://")):
        raise ValueError("DATABASE_URL must be a PostgreSQL URL (postgresql+psycopg://...)")
    return create_engine(url, pool_pre_ping=True)


def create_schema(engine: Engine) -> None:
    """Create all NPS tables on PostgreSQL."""
    Base.metadata.create_all(engine)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Return a session factory with expire_on_commit disabled."""
    return sessionmaker(engine, expire_on_commit=False)


def persist_run(
    session_factory: sessionmaker[Session],
    *,
    user_id: str,
    thread_id: str,
    run: dict[str, Any],
    callbacks: list[dict[str, Any]],
) -> str:
    """Write one run and its approved callbacks in one atomic transaction. Returns run_id."""
    run_id = str(uuid.uuid4())
    with session_factory() as session, session.begin():
        session.add(NpsRun(run_id=run_id, user_id=user_id, thread_id=thread_id, **run))
        for row in callbacks:
            session.add(NpsCallback(run_id=run_id, approved_by=user_id, **row))
    return run_id


def list_runs(session_factory: sessionmaker[Session], user_id: str) -> list[dict[str, Any]]:
    """Return persisted runs scoped strictly to `user_id`."""
    with session_factory() as session:
        rows = session.scalars(select(NpsRun).where(NpsRun.user_id == user_id)).all()
        return [
            {
                "run_id": r.run_id,
                "alert_level": r.alert_level,
                "fact_check_passed": r.fact_check_passed,
            }
            for r in rows
        ]
