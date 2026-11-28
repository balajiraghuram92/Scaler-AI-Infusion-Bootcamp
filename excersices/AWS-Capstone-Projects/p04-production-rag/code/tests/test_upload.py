"""Upload checks: type allow-list, size limit, content check, and a stable SHA-256 for de-duplication."""

import hashlib

import pytest

from app.ingest.upload import MAX_UPLOAD_BYTES, validate_upload

MARKDOWN = "# Returns\nItems can be returned within 30 days.\n".encode("utf-8")


def test_a_markdown_upload_passes_and_hashes_its_bytes() -> None:
    info = validate_upload("returns-policy.md", MARKDOWN)
    assert info.suffix == ".md"
    assert info.size == len(MARKDOWN)
    assert info.sha256 == hashlib.sha256(MARKDOWN).hexdigest()


def test_the_same_bytes_under_another_name_have_the_same_hash() -> None:
    assert validate_upload("a.md", MARKDOWN).sha256 == validate_upload("copy-of-a.md", MARKDOWN).sha256


@pytest.mark.parametrize("name", ["setup.exe", "notes", "script.sh"])
def test_unlisted_types_are_rejected(name: str) -> None:
    with pytest.raises(ValueError):
        validate_upload(name, MARKDOWN)


def test_an_empty_file_is_rejected() -> None:
    with pytest.raises(ValueError):
        validate_upload("empty.md", b"")


def test_a_file_over_the_limit_is_rejected() -> None:
    with pytest.raises(ValueError):
        validate_upload("big.md", b"a" * (MAX_UPLOAD_BYTES + 1))


def test_a_pdf_name_with_html_content_is_rejected() -> None:
    with pytest.raises(ValueError):
        validate_upload("warranty.pdf", b"<html>not a pdf</html>")


def test_a_pdf_with_the_right_magic_passes() -> None:
    assert validate_upload("warranty.pdf", b"%PDF-1.7\n...").suffix == ".pdf"


def test_an_executable_renamed_to_markdown_is_rejected() -> None:
    with pytest.raises(ValueError):
        validate_upload("notes.md", b"MZ\x90\x00 fake header")


def test_text_files_must_be_utf8() -> None:
    with pytest.raises(ValueError):
        validate_upload("latin.md", "Café".encode("latin-1"))
