"""Document routes: upload (202 when queued, 200 for a duplicate), status, and delete.

Upload checks run in ingest/upload.py. Indexing runs in the worker, so the request never waits for it.
"""

from fastapi import Depends, FastAPI, File, Form, HTTPException, Response, UploadFile

from app.access import parse_access
from app.api import require_tenant
from app.ingest.intake import DocumentIntake
from app.ingest.jobs import JobRecord
from app.ingest.upload import MAX_UPLOAD_BYTES

DOC_STATUSES = ("active", "archived")


def _job_view(job: JobRecord) -> dict[str, object]:
    return {
        "doc_id": job.doc_id,
        "filename": job.filename,
        "status": job.status.value,
        "attempts": job.attempts,
        "chunks": job.chunks,
        "error": job.error,
    }


def register_document_routes(app: FastAPI, intake: DocumentIntake) -> None:
    @app.post("/documents")
    def upload(
        response: Response,
        file: UploadFile = File(...),
        access: str = Form(default="public"),
        doc_status: str = Form(default="active", alias="status"),
        priority: str = Form(default="interactive"),
        tenant_id: str = Depends(require_tenant),
    ) -> dict[str, object]:
        if doc_status not in DOC_STATUSES:
            raise HTTPException(status_code=400, detail="status must be active or archived")
        try:
            groups = parse_access(access)
            data = file.file.read(MAX_UPLOAD_BYTES + 1)
            job, duplicate = intake.submit(tenant_id, file.filename or "", data, groups, doc_status, priority)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        response.status_code = 200 if duplicate else 202
        return {**_job_view(job), "duplicate": duplicate}

    @app.get("/documents/{doc_id}")
    def document_status(doc_id: str, tenant_id: str = Depends(require_tenant)) -> dict[str, object]:
        job = intake.status(tenant_id, doc_id)
        if job is None:
            raise HTTPException(status_code=404, detail="document not found")
        return _job_view(job)

    @app.delete("/documents/{doc_id}")
    def delete_document(doc_id: str, tenant_id: str = Depends(require_tenant)) -> dict[str, int]:
        if intake.status(tenant_id, doc_id) is None:
            raise HTTPException(status_code=404, detail="document not found")
        return {"removed_chunks": intake.delete(tenant_id, doc_id)}
