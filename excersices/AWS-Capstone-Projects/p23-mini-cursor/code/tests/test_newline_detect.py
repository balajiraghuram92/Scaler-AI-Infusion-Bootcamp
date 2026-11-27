"""Line-ending detection for the file tools, 28 Nov 2026 build pass: the edge cases a Windows checkout produces. Offline.

Windows checkouts can have a CRLF file with one stray LF, an LF file with one CRLF line, or no line breaks at all.
These are the cases the reference rule (CRLF when at least half the breaks are CRLF) decides.
"""

from __future__ import annotations

from app.tools.newlines import CRLF, LF, detect_newline, from_lf, to_lf


def test_a_file_with_no_line_breaks_is_lf():
    assert detect_newline(b"x = 1") == LF


def test_an_all_crlf_file_is_crlf():
    assert detect_newline(b"a\r\nb\r\nc\r\n") == CRLF


def test_one_crlf_in_a_long_lf_file_is_lf():
    raw = b"line\n" * 10 + b"odd\r\n"
    assert detect_newline(raw) == LF


def test_a_mostly_crlf_file_with_one_stray_lf_is_crlf():
    raw = b"a\r\nb\r\nc\r\nd\nE\r\n"  # 4 CRLF, 5 LF in total: half or more are CRLF
    assert detect_newline(raw) == CRLF


def test_from_lf_does_not_double_a_cr_the_model_typed():
    assert from_lf("a\r\nb\n", CRLF) == "a\r\nb\r\n"


def test_to_lf_round_trips_a_crlf_text():
    assert to_lf("a\r\nb\r\n") == "a\nb\n"
    assert from_lf(to_lf("a\r\nb\r\n"), CRLF) == "a\r\nb\r\n"
