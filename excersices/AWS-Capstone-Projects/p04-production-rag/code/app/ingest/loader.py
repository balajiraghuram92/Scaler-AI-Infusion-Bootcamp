"""Load one source file into a SourceDoc. The suffix decides the parser; unknown suffixes fail."""

from pathlib import Path

from app.ingest.errors import PermanentIngestError
from app.ingest.html_markdown import html_to_markdown
from app.ingest.ocr import NotConfiguredOcr, OcrProvider
from app.ingest.pdf_adapter import extract_pdf_text
from app.schemas import SourceDoc

PUBLIC_BASE_URL = "https://pinecrest.example/help"  # fictional host for the demo store


def doc_url(doc_id: str) -> str:
    """The public URL of a document is built from its id, which is unique, not from its file name."""
    return f"{PUBLIC_BASE_URL}/{doc_id}"


def _title_of(markdown: str, fallback: str) -> str:
    for line in markdown.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def load_document(path: Path, tenant_id: str, ocr: OcrProvider | None = None) -> SourceDoc:
    suffix = path.suffix.lower()
    if suffix in {".md", ".markdown"}:
        markdown = path.read_text(encoding="utf-8")
    elif suffix in {".html", ".htm"}:
        markdown = html_to_markdown(path.read_text(encoding="utf-8"))
    elif suffix == ".pdf":
        markdown = extract_pdf_text(path, ocr)
    elif suffix in {".png", ".jpg", ".jpeg"}:
        markdown = (ocr or NotConfiguredOcr()).extract_text(path.read_bytes())
    else:
        raise PermanentIngestError(f"unsupported source type: {path.name}")
    if not markdown.strip():
        raise PermanentIngestError(f"{path.name} has no text to index")

    doc_id = path.stem
    return SourceDoc(
        tenant_id=tenant_id,
        doc_id=doc_id,
        title=_title_of(markdown, fallback=doc_id),
        url=doc_url(doc_id),
        markdown=markdown,
    )
