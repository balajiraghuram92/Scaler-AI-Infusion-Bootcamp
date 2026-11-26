"""OCR sits behind an interface. The default must fail loudly and never index empty text."""

from pathlib import Path

import pytest

from app.ingest.loader import load_document
from app.ingest.ocr import NotConfiguredOcr, OcrNotConfiguredError


def test_default_ocr_raises_a_clear_error() -> None:
    with pytest.raises(OcrNotConfiguredError, match="OCR is not configured"):
        NotConfiguredOcr().extract_text(b"\x89PNG")


def test_loading_an_image_without_ocr_fails(tmp_path: Path) -> None:
    image = tmp_path / "scan.png"
    image.write_bytes(b"\x89PNG\r\n")
    with pytest.raises(OcrNotConfiguredError, match="OCR is not configured"):
        load_document(image, "pinecrest")


def test_an_injected_ocr_provider_is_used(tmp_path: Path) -> None:
    class FakeOcr:
        def extract_text(self, image_bytes: bytes) -> str:
            return "# Scanned receipt\n\nReturns accepted within 30 days."

    image = tmp_path / "receipt.jpg"
    image.write_bytes(b"jpeg-bytes")
    doc = load_document(image, "pinecrest", ocr=FakeOcr())
    assert doc.title == "Scanned receipt"
    assert "30 days" in doc.markdown


def test_unknown_suffix_is_rejected(tmp_path: Path) -> None:
    odd = tmp_path / "notes.xyz"
    odd.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="unsupported"):
        load_document(odd, "pinecrest")
