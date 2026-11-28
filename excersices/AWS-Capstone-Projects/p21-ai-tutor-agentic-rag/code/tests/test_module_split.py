"""27 Nov open-items pass: the guard and the chunker were split into smaller modules. Offline.

These tests fail before the split (the modules do not exist) and pass after it, and they check
that the public names still resolve from the old import paths used by the rest of the app.
"""

import json
from pathlib import Path

from app.kbshell import guard, options
from app.kbshell.guard import GuardError, validate
from app.pipeline import chunking, packing


def test_guard_error_is_the_same_object_in_options_and_guard(tmp_path):
    assert guard.GuardError is options.GuardError
    assert issubclass(GuardError, ValueError)
    kb = tmp_path / "kb"
    kb.mkdir()
    try:
        validate("cat ../secret.txt", kb)
    except GuardError as error:
        assert "escapes the knowledge base" in str(error)
    else:
        raise AssertionError("a path outside the knowledge base must be refused")


def test_refusal_text_still_names_the_allowed_forms(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    try:
        validate("sed -i s/a/b/ raw/x.md", kb)
    except GuardError as error:
        assert "sed -n START,ENDp FILE" in str(error)
    else:
        raise AssertionError("sed -i must be refused")


def test_packing_keeps_a_fenced_block_whole_and_chunking_reuses_the_count():
    text = "Intro words.\n\n```python\n# a comment inside code\nx = 1\n```"
    units = packing.split_units(text)
    assert units[0] == "Intro words."
    assert units[1].startswith("```python") and units[1].endswith("```")
    assert "# a comment inside code" in units[1]
    assert chunking.count_tokens is packing.count_tokens


def test_split_big_never_cuts_a_code_unit():
    code = "```python\n" + "value = 1\n" * 200 + "```"
    assert packing.split_big([code], target=50) == [code]


def test_split_big_cuts_a_long_prose_unit_at_line_boundaries():
    prose = "\n".join(f"line {i} has some words in it" for i in range(200))
    pieces = packing.split_big([prose], target=60)
    assert len(pieces) > 1
    assert "\n".join(pieces) == prose


def test_fixture_of_unanswerable_questions_has_five_cases():
    path = Path(__file__).parent / "fixtures" / "unanswerable_questions.json"
    cases = json.loads(path.read_text(encoding="utf-8"))
    assert len(cases) == 5
    assert all(c["expected"] == "not_covered" and c["question"] and c["reason"] for c in cases)
