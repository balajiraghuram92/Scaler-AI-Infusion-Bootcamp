"""Optional PDF adapter (needs the pypdf package). It reads the text layer of each page.

A page with no text layer is a scanned page. With no OcrProvider the adapter raises
OcrNotConfiguredError instead of inventing text. With one, the provider reads each image on that page.
"""

from pathlib import Path
from typing import Any

from app.ingest.errors import PermanentIngestError
from app.ingest.ocr import OcrNotConfiguredError, OcrProvider


def extract_pdf_text(path: Path, ocr: OcrProvider | None = None) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ValueError("PDF support needs the optional pypdf package: pip install pypdf") from exc

    try:
        reader = PdfReader(str(path))
        texts = [(page.extract_text() or "").strip() for page in reader.pages]
    except Exception as exc:  # pypdf raises several error types for a corrupt or encrypted file
        raise PermanentIngestError(f"{path.name} is not a readable PDF: {type(exc).__name__}") from exc
    pages: list[str] = []
    for number, (page, text) in enumerate(zip(reader.pages, texts), start=1):
        if not text:
            text = _ocr_page(path, number, page, ocr)
        pages.append(text)
    return "\n\n".join(pages)


def _ocr_page(path: Path, number: int, page: Any, ocr: OcrProvider | None) -> str:
    if ocr is None:
        raise OcrNotConfiguredError(
            f"{path.name} page {number} has no text layer; "
            "pass an OcrProvider to load_document() to read scanned pages"
        )
    images = page.images
    if not images:
        raise PermanentIngestError(f"{path.name} page {number} has no text layer and no images to OCR")
    text = "\n".join(ocr.extract_text(image.data).strip() for image in images).strip()
    if not text:
        raise ValueError(f"OCR returned no text for {path.name} page {number}")
    return text
