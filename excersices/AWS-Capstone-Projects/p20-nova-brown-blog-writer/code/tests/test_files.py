"""Files on disk: safe paths, version names, local file reading. Offline, uses tmp_path. Phase 2."""

from __future__ import annotations

import json

import pytest

from app.tools.files import safe_child, version_name, write_text
from app.tools.local import read_local_file


def test_names_inside_the_folder_are_allowed(tmp_path):
    assert safe_child(tmp_path, ".nova/perplexity_results.md").parent.name == ".nova"


@pytest.mark.parametrize("name", ["../secrets.txt", "/etc/passwd"])
def test_names_that_leave_the_folder_are_refused(tmp_path, name):
    with pytest.raises(ValueError, match="leaves the article folder"):
        safe_child(tmp_path, name)


def test_write_text_creates_parent_folders(tmp_path):
    target = write_text(tmp_path, ".nova/note.md", "hello")
    assert target.read_text(encoding="utf-8") == "hello"


def test_version_names_are_zero_padded():
    assert version_name(0) == "article_000.md"
    assert version_name(12) == "article_012.md"
    with pytest.raises(ValueError):
        version_name(-1)


def test_notebook_is_read_as_its_code_and_markdown_cells(tmp_path):
    notebook = {
        "cells": [
            {"cell_type": "markdown", "source": ["# Tools\n"]},
            {"cell_type": "code", "source": ["print('hi')"]},
            {"cell_type": "raw", "source": ["ignored"]},
        ]
    }
    (tmp_path / "tools.ipynb").write_text(json.dumps(notebook), encoding="utf-8")

    text = read_local_file(tmp_path, "tools.ipynb")

    assert "# Tools" in text and "print('hi')" in text and "ignored" not in text


def test_unsupported_local_file_type_is_refused(tmp_path):
    (tmp_path / "data.csv").write_text("a,b", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported local file type"):
        read_local_file(tmp_path, "data.csv")
