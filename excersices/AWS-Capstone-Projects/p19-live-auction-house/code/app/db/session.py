"""Engine and session factory.

SQLite gets cross-thread access and a busy timeout so the offline race test can run two threads
against one file. PostgreSQL uses the default driver settings.
"""

from __future__ import annotations

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Base

SQLITE_BUSY_TIMEOUT_SECONDS = 10


def make_engine(database_url: str) -> Engine:
    if not database_url:
        raise ValueError("database_url is required")
    connect_args: dict[str, object] = {}
    is_sqlite = database_url.startswith("sqlite")
    if is_sqlite:
        connect_args = {"check_same_thread": False, "timeout": SQLITE_BUSY_TIMEOUT_SECONDS}
    engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)
    if is_sqlite:
        _sqlite_begin_immediate(engine)
    return engine


def _sqlite_begin_immediate(engine: Engine) -> None:
    """Take SQLite's write lock when a transaction starts (SQLAlchemy's documented recipe).

    Without this, a SELECT followed by an UPDATE can deadlock between two threads and fail with
    "database is locked" instead of a clean rowcount of 0. The CAS predicate still decides the winner.
    """

    @event.listens_for(engine, "connect")
    def _no_implicit_begin(dbapi_connection, _record) -> None:  # type: ignore[no-untyped-def]
        dbapi_connection.isolation_level = None

    @event.listens_for(engine, "begin")
    def _begin_immediate(conn: Connection) -> None:
        conn.exec_driver_sql("BEGIN IMMEDIATE")


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)


def create_schema(engine: Engine) -> None:
    Base.metadata.create_all(engine)
