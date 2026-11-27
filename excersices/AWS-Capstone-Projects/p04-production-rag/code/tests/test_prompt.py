"""Answer prompt: a title is an attribute value, so quotes and angle brackets in it are escaped."""

from app.answer.prompt import build_answer_prompt
from app.schemas import Chunk


def test_title_quotes_and_brackets_are_escaped_in_the_source_tag() -> None:
    chunk = Chunk(
        chunk_id="c1",
        tenant_id="pinecrest",
        doc_id="returns",
        title='Returns "2025" <draft>',
        url="https://pinecrest.example/help/returns",
        heading_path=[],
        ordinal=0,
        text="Items can be returned within 30 days.",
    )
    prompt = build_answer_prompt("How many days?", [("S1", chunk)])
    assert 'title="Returns &quot;2025&quot; &lt;draft&gt;"' in prompt
    assert 'title="Returns "2025"' not in prompt
