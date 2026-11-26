"""OCR sits behind an interface. The default raises; there is no silent fallback to empty text."""

from typing import Protocol


class OcrNotConfiguredError(RuntimeError):
    pass


class OcrProvider(Protocol):
    def extract_text(self, image_bytes: bytes) -> str: ...


class NotConfiguredOcr:
    """Default OCR. Any call fails loudly so a scanned file is never indexed as empty text."""

    def extract_text(self, image_bytes: bytes) -> str:
        raise OcrNotConfiguredError(
            "OCR is not configured: pass an OcrProvider to load_document() to read images or scanned pages"
        )
