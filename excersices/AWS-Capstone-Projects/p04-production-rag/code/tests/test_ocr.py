"""OCR sits behind an interface. The default must fail loudly and never index empty text."""

import sys
import types
from pathlib import Path

import pytest

from app.ingest.errors import PermanentIngestError
from app.ingest.loader import load_document
from app.ingest.ocr import NotConfiguredOcr, OcrNotConfiguredError
from app.ingest.pdf_adapter import extract_pdf_text


class FakeOcr:
    def extract_text(self, image_bytes: bytes) -> str:
        return "Scanned page text from " + image_bytes.decode()


class FakeImage:
    def __init__(self, data: bytes) -> None:
        self.data = data


class FakePage:
    def __init__(self, text: str, images: list[FakeImage]) -> None:
        self._text = text
        self.images = images

    def extract_text(self) -> str:
        return self._text


def use_fake_pypdf(monkeypatch: pytest.MonkeyPatch, pages: list[FakePage]) -> None:
    """Replace the pypdf package with a fake reader, so no real PDF file is needed."""

    class FakeReader:
        def __init__(self, path: str) -> None:
            self.pages = pages

    module = types.ModuleType("pypdf")
    module.PdfReader = FakeReader  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "pypdf", module)


def test_default_ocr_raises_a_clear_error() -> None:
    with pytest.raises(OcrNotConfiguredError, match="OCR is not configured"):
        NotConfiguredOcr().extract_text(b"\x89PNG")


def test_loading_an_image_without_ocr_fails(tmp_path: Path) -> None:
    image = tmp_path / "scan.png"
    image.write_bytes(b"\x89PNG\r\n")
    with pytest.raises(OcrNotConfiguredError, match="OCR is not configured"):
        load_document(image, "pinecrest")


def test_an_injected_ocr_provider_is_used(tmp_path: Path) -> None:
    class ReceiptOcr:
        def extract_text(self, image_bytes: bytes) -> str:
            return "# Scanned receipt\n\nReturns accepted within 30 days."

    image = tmp_path / "receipt.jpg"
    image.write_bytes(b"jpeg-bytes")
    doc = load_document(image, "pinecrest", ocr=ReceiptOcr())
    assert doc.title == "Scanned receipt"
    assert "30 days" in doc.markdown


def test_empty_ocr_output_is_never_indexed(tmp_path: Path) -> None:
    class BlankOcr:
        def extract_text(self, image_bytes: bytes) -> str:
            return "   \n"

    image = tmp_path / "blank.png"
    image.write_bytes(b"\x89PNG")
    with pytest.raises(ValueError, match="no text to index"):
        load_document(image, "pinecrest", ocr=BlankOcr())


def test_unknown_suffix_is_rejected(tmp_path: Path) -> None:
    odd = tmp_path / "notes.xyz"
    odd.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="unsupported"):
        load_document(odd, "pinecrest")


def test_pdf_page_without_text_and_without_ocr_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use_fake_pypdf(monkeypatch, [FakePage("Text layer page.", []), FakePage("", [])])
    with pytest.raises(OcrNotConfiguredError, match="page 2 has no text layer"):
        extract_pdf_text(tmp_path / "scan.pdf")


def test_pdf_scanned_page_is_read_with_the_injected_ocr(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use_fake_pypdf(monkeypatch, [FakePage("Text layer page.", []), FakePage("", [FakeImage(b"p2")])])
    text = extract_pdf_text(tmp_path / "scan.pdf", ocr=FakeOcr())
    assert text == "Text layer page.\n\nScanned page text from p2"


def test_loader_passes_the_ocr_provider_to_pdf_pages(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use_fake_pypdf(monkeypatch, [FakePage("", [FakeImage(b"p1")])])
    pdf = tmp_path / "scan.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    doc = load_document(pdf, "pinecrest", ocr=FakeOcr())
    assert doc.markdown == "Scanned page text from p1"


def test_a_corrupt_pdf_is_a_permanent_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # pypdf raises its own error types for a corrupt file. The worker must not retry these when fail-fast is on.
    class BrokenReader:
        def __init__(self, path: str) -> None:
            raise ValueError("EOF marker not found")

    module = types.ModuleType("pypdf")
    module.PdfReader = BrokenReader  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "pypdf", module)
    with pytest.raises(PermanentIngestError, match="not a readable PDF"):
        extract_pdf_text(tmp_path / "broken.pdf", ocr=FakeOcr())


def test_a_pdf_page_with_no_text_and_no_images_is_permanent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use_fake_pypdf(monkeypatch, [FakePage("", [])])
    with pytest.raises(PermanentIngestError):
        extract_pdf_text(tmp_path / "blank.pdf", ocr=FakeOcr())
