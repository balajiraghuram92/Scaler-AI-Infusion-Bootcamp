"""Engine and session factory. PostgreSQL only, and TLS is required (ADR-001, DESIGN D10).

The URL must carry sslmode=require (or verify-ca / verify-full). make_engine refuses a URL without it,
so a connection string copied without TLS cannot reach the database.
"""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker

TLS_MODES = frozenset({"require", "verify-ca", "verify-full"})


def make_engine(database_url: str) -> Engine:
    if not database_url.startswith("postgresql"):
        raise ValueError("DATABASE_URL must be a PostgreSQL URL, for example postgresql+psycopg://...")
    if make_url(database_url).query.get("sslmode") not in TLS_MODES:
        raise ValueError("DATABASE_URL must include ?sslmode=require (TLS is required; see DESIGN D10)")
    # pool_pre_ping: a scaled-to-zero or restarted server closes idle connections; ping before use.
    return create_engine(database_url, pool_pre_ping=True, pool_size=5, max_overflow=5)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)
