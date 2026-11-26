"""Model JSON parsing fails closed, and citations and abstentions are read the same way in every pattern."""

from app.llm.outputs import ChunkGrade, JudgeVerdict
from app.llm.json_io import parse_json_output
from app.patterns.common import extract_citations, is_abstention


def test_fenced_json_is_accepted():
    raw = '```json\n{"relevant": true}\n```'
    assert parse_json_output(raw, ChunkGrade) == ChunkGrade(relevant=True)


def test_prose_and_out_of_range_values_return_none():
    assert parse_json_output("sure, it is relevant", ChunkGrade) is None
    assert parse_json_output('{"score": 1.5}', JudgeVerdict) is None


def test_citations_keep_order_drop_duplicates_and_ignore_plain_brackets():
    text = "A [trade-surveillance-policy#1] B [web:1] C [trade-surveillance-policy#1] D [not a cite]"
    assert extract_citations(text) == ["trade-surveillance-policy#1", "web:1"]


def test_abstention_is_detected_at_the_start_of_the_answer():
    assert is_abstention("INSUFFICIENT_EVIDENCE: nothing found")
    assert is_abstention("  insufficient_evidence")
    assert not is_abstention("Close the alert within 2 business days [trade-surveillance-policy#1].")
