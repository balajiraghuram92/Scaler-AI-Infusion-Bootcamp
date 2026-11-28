"""27 Nov fix pass: CRLF files keep CRLF on write, and the model sees LF text. Offline.

Before the fix, read_file/write_file used Python text mode: a CRLF file came back with LF lines and
was written back with LF only, so every line showed up in the diff. These tests fail on that code.
"""

from __future__ import annotations

from pathlib import Path

from app.config import DEFAULT_LIMITS
from app.guards import Workspace
from app.state import RunLog, ToolContext
from app.tools.files import read_file, write_file
from app.tools.newlines import detect_newline, from_lf, to_lf
from helpers import Approvals


def _ctx(workspace: Path) -> ToolContext:
    return ToolContext(ws=Workspace(workspace), log=RunLog(), limits=DEFAULT_LIMITS, approve=Approvals())


def _to_crlf(workspace: Path, name: str) -> str:
    """Rewrite a sample file with CRLF line endings and return its LF text."""
    lf_text = (workspace / name).read_text(encoding="utf-8")
    (workspace / name).write_bytes(lf_text.replace("\n", "\r\n").encode("utf-8"))
    return lf_text


def test_the_model_sees_lf_text_for_a_crlf_file(workspace: Path) -> None:
    lf_text = _to_crlf(workspace, "bill_splitter.py")
    shown = read_file(_ctx(workspace), "bill_splitter.py")
    assert "\r" not in shown
    assert shown == lf_text


def test_a_write_to_a_crlf_file_keeps_crlf_on_every_line(workspace: Path) -> None:
    lf_text = _to_crlf(workspace, "bill_splitter.py")
    ctx = _ctx(workspace)
    read_file(ctx, "bill_splitter.py")
    edited = lf_text.replace("tip_percent\n", "tip_percent / 100\n")
    assert "REJECTED" not in write_file(ctx, "bill_splitter.py", edited)
    data = (workspace / "bill_splitter.py").read_bytes()
    assert data.count(b"\r\n") == edited.count("\n")  # every line ends CRLF
    assert b"\r\r" not in data  # no doubled CR from text mode
    assert data.replace(b"\r\n", b"\n").decode("utf-8") == edited


def test_a_crlf_text_sent_by_the_model_is_not_doubled(workspace: Path) -> None:
    lf_text = _to_crlf(workspace, "bill_splitter.py")
    ctx = _ctx(workspace)
    read_file(ctx, "bill_splitter.py")
    edited = lf_text.replace("tip_percent\n", "tip_percent / 100\n").replace("\n", "\r\n")
    write_file(ctx, "bill_splitter.py", edited)
    data = (workspace / "bill_splitter.py").read_bytes()
    assert b"\r\r" not in data
    assert data.count(b"\r\n") == lf_text.count("\n")


def test_a_lf_file_stays_lf(workspace: Path) -> None:
    original = (workspace / "bill_splitter.py").read_bytes()
    ctx = _ctx(workspace)
    read_file(ctx, "bill_splitter.py")
    edited = original.decode("utf-8").replace("tip_percent\n", "tip_percent / 100\n")
    write_file(ctx, "bill_splitter.py", edited)
    data = (workspace / "bill_splitter.py").read_bytes()
    assert b"\r" not in data


def test_same_text_in_crlf_clothing_is_no_change(workspace: Path) -> None:
    lf_text = _to_crlf(workspace, "bill_splitter.py")
    before = (workspace / "bill_splitter.py").read_bytes()
    ctx = _ctx(workspace)
    read_file(ctx, "bill_splitter.py")
    assert write_file(ctx, "bill_splitter.py", lf_text).startswith("no change")
    assert (workspace / "bill_splitter.py").read_bytes() == before


def test_helpers_detect_and_convert_line_endings() -> None:
    assert detect_newline(b"a\r\nb\r\n") == "\r\n"
    assert detect_newline(b"a\nb\n") == "\n"
    assert detect_newline(b"no breaks") == "\n"
    assert to_lf("a\r\nb\n") == "a\nb\n"
    assert from_lf("a\r\nb\n", "\r\n") == "a\r\nb\r\n"
