"""Guideline link extraction: GitHub, YouTube, other web and local files. Pure regex, offline. Phase 2."""

from __future__ import annotations

from app.tools.links import extract_links
from tests.fakes import FIXTURES


def test_fictional_guideline_is_sorted_into_four_groups():
    links = extract_links((FIXTURES / "guideline.md").read_text(encoding="utf-8"))

    assert links.github == ["https://github.com/example-labs/fictional-agents/blob/main/notes.md"]
    assert links.youtube == ["https://www.youtube.com/watch?v=abc123"]
    assert links.web == [
        "https://docs.example-vendor.test/tools/guide.html",
        "https://blog.example-labs.test/context",
    ]
    assert links.local == ["sample/demo_agent.py", "notebooks/tools.ipynb"]


def test_file_name_inside_a_url_is_not_reported_as_local():
    links = extract_links("See https://github.com/x/y/blob/main/notes.md for details.")
    assert links.local == []


def test_duplicate_links_are_reported_once():
    links = extract_links("https://blog.example-labs.test/a and again https://blog.example-labs.test/a")
    assert links.web == ["https://blog.example-labs.test/a"]
