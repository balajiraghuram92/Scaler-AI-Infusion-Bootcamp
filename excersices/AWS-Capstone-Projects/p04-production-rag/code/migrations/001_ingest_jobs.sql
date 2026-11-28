-- 001_ingest_jobs.sql: durable ingest job table (DESIGN section 12, item 14; replaces the in-memory JobStore).
-- Columns match app/ingest/pg_jobs.py JobRow. tests/test_job_store.py checks that the names agree.
-- Apply with: python -m app.main init-db (it runs this file after create_schema).

CREATE TABLE IF NOT EXISTS ingest_jobs (
    tenant_id   VARCHAR(64)  NOT NULL,
    doc_id      VARCHAR(128) NOT NULL,
    filename    TEXT         NOT NULL,
    sha256      VARCHAR(64)  NOT NULL,
    blob_path   TEXT         NOT NULL,
    access      JSONB        NOT NULL,
    doc_status  VARCHAR(16)  NOT NULL,
    priority    VARCHAR(16)  NOT NULL,
    status      VARCHAR(16)  NOT NULL,
    attempts    INTEGER      NOT NULL DEFAULT 0,
    chunks      INTEGER      NOT NULL DEFAULT 0,
    error       TEXT         NOT NULL DEFAULT '',
    PRIMARY KEY (tenant_id, doc_id),
    UNIQUE (tenant_id, sha256)
);

CREATE INDEX IF NOT EXISTS ingest_jobs_status_idx ON ingest_jobs (status);
