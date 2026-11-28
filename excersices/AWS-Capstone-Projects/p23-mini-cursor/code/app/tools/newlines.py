"""Line endings for the file tools. The model works in LF text; a file keeps the line endings it already had.

27 Nov fix pass. Python's text mode turns CRLF into LF on read, and writes LF back, so every line
of a Windows file changed in the diff. Here the file is read as bytes, its style is detected, and
the text the model sees and the approved diff are LF. On write, the style is put back as bytes.
"""

from __future__ import annotations

CRLF = "\r\n"
LF = "\n"


def detect_newline(raw: bytes) -> str:
    """CRLF when most line breaks are CRLF, else LF. A file with no line breaks is LF."""
    crlf = raw.count(b"\r\n")
    lf = raw.count(b"\n")
    return CRLF if crlf and crlf * 2 >= lf else LF


def to_lf(text: str) -> str:
    return text.replace(CRLF, LF)


def from_lf(text: str, newline: str) -> str:
    """Normalise to LF first, so a CRLF typed by the model is not doubled, then use the file's style."""
    normalised = to_lf(text)
    return normalised if newline == LF else normalised.replace(LF, newline)
