"""The download runs only when the file is missing, and an existing file is never replaced."""

from pathlib import Path

import pytest

from app.ingest.download import download_if_missing


class FakeResponse:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> bool:
        return False


def test_an_existing_file_is_not_downloaded_again(tmp_path: Path):
    doc = tmp_path / "paper.pdf"
    doc.write_bytes(b"%PDF-existing")

    def opener(*args, **kwargs):
        raise AssertionError("no download when the file is already there")

    assert download_if_missing("https://example.test/paper.pdf", doc, opener=opener) is False
    assert doc.read_bytes() == b"%PDF-existing"


def test_a_missing_file_is_written_from_the_url(tmp_path: Path):
    doc = tmp_path / "data" / "paper.pdf"

    done = download_if_missing("https://example.test/paper.pdf", doc, opener=lambda *a, **k: FakeResponse(b"%PDF"))

    assert done is True
    assert doc.read_bytes() == b"%PDF"


def test_a_missing_file_without_a_url_says_what_to_set(tmp_path: Path):
    with pytest.raises(ValueError, match="DOC_URL"):
        download_if_missing("", tmp_path / "paper.pdf")
