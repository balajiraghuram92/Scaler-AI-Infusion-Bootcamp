"""Checks the eval question fixture against the fictional corpus. Offline, no network.

Each gold pair (expected_source, expected_section) must be a chunk that ingest produces.
"""

import json
from pathlib import Path

from app.ingest.chunk import chunk_markdown

FIXTURES = Path(__file__).parent / "fixtures"
CORPUS_DIR = FIXTURES / "corpus"


def _corpus_sections() -> set[tuple[str, str]]:
    """(file name, section label) for every chunk the corpus produces, using the ingest chunker."""
    pairs: set[tuple[str, str]] = set()
    for path in CORPUS_DIR.glob("*.md"):
        for chunk in chunk_markdown(path.name, path.read_text(encoding="utf-8")):
            pairs.add((chunk.source, chunk.section))
    return pairs


def test_every_eval_question_points_at_a_real_corpus_section():
    data = json.loads((FIXTURES / "eval_questions.json").read_text(encoding="utf-8"))
    questions = data["questions"]
    assert len(questions) == 15
    assert len({item["id"] for item in questions}) == 15
    sections = _corpus_sections()
    for item in questions:
        gold = (item["expected_source"], item["expected_section"])
        assert item["question"].strip(), item["id"]
        assert gold in sections, f"{item['id']}: {gold} is not a section of the corpus"
