"""The LLM tool loop: LangChain tool calls, the step cap, and errors that go back to the model. Offline, scripted model."""

from __future__ import annotations

import asyncio

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from app.agents.tool_loop import MAX_TOOL_STEPS, StepCapReached, as_tools, run_tool_loop
from app.servers.nova_server import extract_links
from tests.fakes_tools import ScriptedToolModel, call


def double(n: int) -> dict:
    """Double a number."""
    return {"value": n * 2}


async def add_async(a: int, b: int) -> dict:
    """Add two numbers."""
    return {"sum": a + b}


def boom(text: str) -> str:
    """Always fails."""
    raise RuntimeError("tool broke")


def test_as_tools_keeps_names_and_docstrings():
    tools = as_tools(double, add_async)
    assert set(tools) == {"double", "add_async"}
    assert tools["double"].description == "Double a number."


def test_as_tools_refuses_duplicate_names():
    with pytest.raises(ValueError, match="duplicate tool name"):
        as_tools(double, double)


def test_model_answers_without_tools_in_one_step():
    model = ScriptedToolModel(script=[AIMessage(content="No tools needed.")])
    result = asyncio.run(run_tool_loop(model, as_tools(double), "Hello"))
    assert (result.text, result.steps, result.tool_names) == ("No tools needed.", 1, [])


def test_tool_call_result_goes_back_to_the_model():
    model = ScriptedToolModel(script=[call("double", {"n": 21}, "c1"), AIMessage(content="The answer is 42.")])
    result = asyncio.run(run_tool_loop(model, as_tools(double), "Double 21"))
    assert result.text == "The answer is 42."
    assert result.steps == 2 and result.tool_names == ["double"]
    tool_message = model.seen[1][-1]
    assert isinstance(tool_message, ToolMessage) and '"value": 42' in tool_message.content


def test_async_tools_are_awaited():
    model = ScriptedToolModel(script=[call("add_async", {"a": 2, "b": 3}, "c1"), AIMessage(content="5")])
    result = asyncio.run(run_tool_loop(model, as_tools(add_async), "2 + 3"))
    assert result.text == "5" and '"sum": 5' in model.seen[1][-1].content


def test_step_cap_stops_a_model_that_never_finishes():
    script = [call("double", {"n": i}, f"c{i}") for i in range(MAX_TOOL_STEPS)]
    model = ScriptedToolModel(script=script)
    with pytest.raises(StepCapReached, match=f"after {MAX_TOOL_STEPS} model steps"):
        asyncio.run(run_tool_loop(model, as_tools(double), "loop"))
    assert len(model.seen) == MAX_TOOL_STEPS  # the model is called exactly up to the cap, never beyond


def test_step_cap_does_not_run_the_tool_on_the_last_step():
    calls_made = []

    def counted(n: int) -> dict:
        """Count calls."""
        calls_made.append(n)
        return {"n": n}

    script = [call("counted", {"n": i}, f"c{i}") for i in range(2)]
    model = ScriptedToolModel(script=script)
    with pytest.raises(StepCapReached):
        asyncio.run(run_tool_loop(model, as_tools(counted), "x", max_steps=2))
    assert calls_made == [0]  # the second request is refused before the tool runs


def test_unknown_tool_is_reported_to_the_model_not_raised():
    model = ScriptedToolModel(script=[call("nope", {}, "c1"), AIMessage(content="Sorry, no such tool.")])
    result = asyncio.run(run_tool_loop(model, as_tools(double), "x"))
    assert result.text == "Sorry, no such tool."
    assert "unknown tool nope" in model.seen[1][-1].content


def test_tool_exception_is_reported_as_data():
    model = ScriptedToolModel(script=[call("boom", {"text": "x"}, "c1"), AIMessage(content="It failed.")])
    result = asyncio.run(run_tool_loop(model, as_tools(boom), "x"))
    assert result.text == "It failed."
    assert "RuntimeError: tool broke" in model.seen[1][-1].content


def test_bad_step_cap_fails_fast():
    with pytest.raises(ValueError, match="max_steps must be at least 1"):
        asyncio.run(run_tool_loop(ScriptedToolModel(), as_tools(double), "x", max_steps=0))


def test_nova_extract_links_runs_inside_the_loop():
    markdown = "- [Talk](https://www.youtube.com/watch?v=abc123DEF_-)"
    model = ScriptedToolModel(script=[call("extract_links", {"markdown": markdown}, "c1"),
                                      AIMessage(content="One video found.")])
    result = asyncio.run(run_tool_loop(model, as_tools(extract_links), "Sort these links"))
    assert result.text == "One video found."
    assert "abc123DEF_-" in model.seen[1][-1].content
