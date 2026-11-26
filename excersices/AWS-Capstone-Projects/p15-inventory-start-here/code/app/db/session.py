"""Engine and session factory. PostgreSQL only: the learner's rule is PostgreSQL, not SQLite (see ADR-001)."""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker


def make_engine(database_url: str) -> Engine:
    if not database_url.startswith("postgresql"):
        raise ValueError("DATABASE_URL must be a PostgreSQL URL, for example postgresql+psycopg://...")
    # pool_pre_ping: a scaled-to-zero or restarted server closes idle connections; ping before use.
    return create_engine(database_url, pool_pre_ping=True, pool_size=5, max_overflow=5)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)
