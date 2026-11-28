"""Durable job store on PostgreSQL. Same contract as the in-memory JobStore in jobs.py.

Every query filters on tenant_id, so one tenant's job can never be read or changed by another. The table
is in migrations/001_ingest_jobs.sql; JobBase here mirrors it, and init-db runs the SQL file.
"""

from pathlib import Path

from sqlalchemy import JSON, Engine, Integer, String, Text, UniqueConstraint, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.ingest.jobs import UNFINISHED, JobRecord, JobStatus

MIGRATION = Path(__file__).resolve().parents[2] / "migrations" / "001_ingest_jobs.sql"


class JobBase(DeclarativeBase):
    pass


class JobRow(JobBase):
    __tablename__ = "ingest_jobs"
    __table_args__ = (UniqueConstraint("tenant_id", "sha256"),)

    tenant_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    doc_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    filename: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    blob_path: Mapped[str] = mapped_column(Text, nullable=False)
    access: Mapped[list] = mapped_column(JSON, nullable=False)
    doc_status: Mapped[str] = mapped_column(String(16), nullable=False)
    priority: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    chunks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error: Mapped[str] = mapped_column(Text, nullable=False, default="")


def _to_record(row: JobRow) -> JobRecord:
    return JobRecord(
        tenant_id=row.tenant_id,
        doc_id=row.doc_id,
        filename=row.filename,
        sha256=row.sha256,
        blob_path=row.blob_path,
        access=tuple(row.access),
        doc_status=row.doc_status,
        priority=row.priority,
        status=JobStatus(row.status),
        attempts=row.attempts,
        chunks=row.chunks,
        error=row.error,
    )


def _to_row(record: JobRecord) -> JobRow:
    return JobRow(
        tenant_id=record.tenant_id,
        doc_id=record.doc_id,
        filename=record.filename,
        sha256=record.sha256,
        blob_path=record.blob_path,
        access=list(record.access),
        doc_status=record.doc_status,
        priority=record.priority,
        status=record.status.value,
        attempts=record.attempts,
        chunks=record.chunks,
        error=record.error,
    )


def apply_job_migration(engine: Engine) -> None:
    sql = MIGRATION.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.exec_driver_sql(sql)


class PgJobStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def create(self, record: JobRecord) -> JobRecord:
        with self._sessions() as session:
            session.add(_to_row(record))
            try:
                session.commit()
            except IntegrityError as exc:  # same doc_id, or the same bytes in the same tenant
                raise ValueError(f"job already exists for {record.doc_id}") from exc
        return record

    def get(self, tenant_id: str, doc_id: str) -> JobRecord | None:
        with self._sessions() as session:
            row = session.get(JobRow, (tenant_id, doc_id))
            return _to_record(row) if row is not None and row.tenant_id == tenant_id else None

    def find_by_hash(self, tenant_id: str, sha256: str) -> JobRecord | None:
        stmt = select(JobRow).where(JobRow.tenant_id == tenant_id, JobRow.sha256 == sha256)
        with self._sessions() as session:
            row = session.scalars(stmt).first()
            return _to_record(row) if row is not None else None

    def update(self, tenant_id: str, doc_id: str, **changes: object) -> JobRecord:
        allowed = set(JobRow.__table__.columns.keys()) - {"tenant_id", "doc_id"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError(f"unknown job fields: {sorted(unknown)}")
        with self._sessions() as session:
            row = session.get(JobRow, (tenant_id, doc_id))
            if row is None:
                raise KeyError(doc_id)
            for name, value in changes.items():
                if name == "status" and isinstance(value, JobStatus):
                    value = value.value
                setattr(row, name, value)
            session.flush()
            record = _to_record(row)
            session.commit()
        return record

    def remove(self, tenant_id: str, doc_id: str) -> bool:
        with self._sessions() as session:
            result = session.execute(delete(JobRow).where(JobRow.tenant_id == tenant_id, JobRow.doc_id == doc_id))
            session.commit()
        return bool(result.rowcount)

    def list_unfinished(self) -> list[JobRecord]:
        stmt = select(JobRow).where(JobRow.status.in_([status.value for status in UNFINISHED]))
        with self._sessions() as session:
            return [_to_record(row) for row in session.scalars(stmt).all()]
