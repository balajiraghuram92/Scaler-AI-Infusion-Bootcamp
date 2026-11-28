"""Meter: list-of-blocks replies are joined as text, never printed as a Python list."""

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.core.meter import Meter, reply_text


def _model(content) -> GenericFakeChatModel:
    return GenericFakeChatModel(messages=iter([AIMessage(content=content)]))


def test_string_reply_passes_through() -> None:
    assert Meter(_model('{"a": 1}'), "x").ask("hi") == '{"a": 1}'


def test_list_of_text_blocks_is_joined() -> None:
    blocks = [{"type": "text", "text": '{"a": '}, {"type": "text", "text": "1}"}]
    assert Meter(_model(blocks), "x").ask("hi") == '{"a": 1}'


def test_non_text_blocks_are_skipped() -> None:
    blocks = [{"type": "thinking", "thinking": "private notes"}, {"type": "text", "text": "FINAL"}]
    assert reply_text(blocks) == "FINAL"


def test_the_call_is_counted_once() -> None:
    meter = Meter(_model("ok"), "x")
    meter.ask("hi")
    assert meter.llm_calls == 1
