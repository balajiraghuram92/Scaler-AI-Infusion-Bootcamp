"""Optional PDF adapter (needs the pypdf package). It extracts only the text layer.

A page with no text layer is a scanned page. That needs OCR, so the adapter raises
OcrNotConfiguredError instead of inventing text.
"""

from pathlib import Path

from app.ingest.ocr import OcrNotConfiguredError


def extract_pdf_text(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ValueError("PDF support needs the optional pypdf package: pip install pypdf") from exc

    reader = PdfReader(str(path))
    pages: list[str] = []
    for number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if not text:
            raise OcrNotConfiguredError(
                f"{path.name} page {number} has no text layer; OCR is not configured for PDF pages"
            )
        pages.append(text)
    return "\n\n".join(pages)
