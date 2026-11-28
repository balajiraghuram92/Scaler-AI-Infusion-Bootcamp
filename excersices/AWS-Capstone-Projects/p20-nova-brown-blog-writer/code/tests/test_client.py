"""Terminal client commands over a fake session (27 Nov pass). Offline; the MCP SDK is not imported here."""

from __future__ import annotations

import asyncio
import json

import pytest

from app.client import HELP, parse_line, repl, run_command


class FakeSession:
    async def list_tools(self) -> list[str]:
        return ["research_round", "extract_links"]

    async def list_prompts(self) -> list[str]:
        return ["research_workflow"]

    async def get_prompt(self, name: str) -> str:
        return f"prompt text for {name}"

    async def call_tool(self, name: str, args: dict) -> dict:
        return {"tool": name, "args": args}


def test_parse_line_lowercases_the_command_and_keeps_the_rest():
    # parse_line only splits off the command; run_command splits the tool name from the JSON args.
    assert parse_line('  CALL extract_links {"markdown": "x"} ') == ("call", 'extract_links {"markdown": "x"}')


def test_tools_and_prompts_list_names():
    assert asyncio.run(run_command(FakeSession(), "tools")) == "research_round\nextract_links"
    assert asyncio.run(run_command(FakeSession(), "prompts")) == "research_workflow"


def test_prompt_returns_its_text_and_needs_a_name():
    assert asyncio.run(run_command(FakeSession(), "prompt research_workflow")) == "prompt text for research_workflow"
    with pytest.raises(ValueError, match="usage: prompt"):
        asyncio.run(run_command(FakeSession(), "prompt"))


def test_call_sends_a_json_object_and_prints_the_answer():
    answer = asyncio.run(run_command(FakeSession(), 'call extract_links {"markdown": "see [x](https://a.example)"}'))
    assert json.loads(answer) == {"tool": "extract_links", "args": {"markdown": "see [x](https://a.example)"}}


def test_call_refuses_bad_json_and_non_object_arguments():
    with pytest.raises(ValueError, match="not JSON"):
        asyncio.run(run_command(FakeSession(), "call extract_links {oops"))
    with pytest.raises(ValueError, match="must be a JSON object"):
        asyncio.run(run_command(FakeSession(), "call extract_links [1, 2]"))


def test_unknown_command_names_itself_and_lists_the_commands():
    with pytest.raises(ValueError, match="unknown command 'bogus'"):
        asyncio.run(run_command(FakeSession(), "bogus"))
    assert asyncio.run(run_command(FakeSession(), "help")) == HELP


def test_repl_prints_errors_and_keeps_going_until_quit():
    lines = iter(["tools", "bogus", "quit", "tools"])
    written: list[str] = []

    async def read(prompt: str) -> str:
        return next(lines)

    asyncio.run(repl(FakeSession(), read, written.append))
    assert written[0] == HELP
    assert written[1] == "research_round\nextract_links"
    assert written[2].startswith("error: unknown command 'bogus'")
    assert len(written) == 3  # the line after quit is never read
