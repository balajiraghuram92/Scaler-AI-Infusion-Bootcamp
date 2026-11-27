"""P2. The tool gate allows only search and fetch. Refused names are recorded and never run."""
import asyncio

import pytest

from app.security.tool_gate import ALLOWED_TOOLS, ToolGate


def test_the_gate_refuses_any_tool_outside_the_allowlist():
    gate = ToolGate()

    async def send_email() -> str:
        return "sent"

    with pytest.raises(PermissionError):
        asyncio.run(gate.run("send_email", send_email))
    assert gate.denied == ["send_email"]
    assert gate.calls == []


def test_allowed_names_run_and_are_recorded():
    gate = ToolGate()

    async def search() -> str:
        return "hits"

    assert asyncio.run(gate.run("search", search)) == "hits"
    assert gate.calls == ["search"]
    assert ALLOWED_TOOLS == {"search", "fetch"}
