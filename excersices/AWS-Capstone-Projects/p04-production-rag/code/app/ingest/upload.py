"""Upload checks: allow-list by suffix, a size limit, a content check, and a SHA-256 for de-duplication.

The same bytes always give the same hash, so a second upload of one file is a duplicate, not a new job.
"""

import hashlib
from dataclasses import dataclass

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
ALLOWED_SUFFIXES = {".md", ".markdown", ".html", ".htm", ".pdf", ".png", ".jpg", ".jpeg"}
_MAGIC = {".pdf": b"%PDF-", ".png": b"\x89PNG", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}
_EXECUTABLE = (b"MZ", b"\x7fELF", b"#!")


@dataclass(frozen=True)
class UploadInfo:
    filename: str
    suffix: str
    size: int
    sha256: str


def validate_upload(filename: str, data: bytes) -> UploadInfo:
    suffix = ("." + filename.rsplit(".", 1)[-1]).lower() if "." in filename else ""
    if suffix not in ALLOWED_SUFFIXES:
        raise ValueError(f"file type {suffix or '(none)'} is not allowed")
    if not data:
        raise ValueError("the file is empty")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError(f"the file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB")
    magic = _MAGIC.get(suffix)
    if magic is None and data.startswith(_EXECUTABLE):
        raise ValueError("executable content is not accepted")
    if magic is not None and not data.startswith(magic):
        raise ValueError(f"the content does not look like a {suffix} file")
    if suffix in {".md", ".markdown", ".html", ".htm"}:
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("text files must be UTF-8") from exc
    return UploadInfo(filename=filename, suffix=suffix, size=len(data), sha256=hashlib.sha256(data).hexdigest())
