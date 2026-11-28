"""LLM tool loop (28 Nov build pass): the model picks tools through LangChain tool calling, the code runs them.

- as_tools(): wraps plain functions (sync or async) as LangChain tools; the docstring becomes the description.
- run_tool_loop(): binds the tools, calls the model, runs each requested tool and returns its result as a ToolMessage.
  A tool error or an unknown tool name goes back to the model as data, so the model can recover.
- Step cap: the model is called at most max_steps times. If it still asks for tools on the last step, the loop
  raises StepCapReached and does not run those tools, so a loop can never run forever or return a half answer.
"""

from __future__ import annotations

import inspect
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langchain_core.tools import BaseTool, StructuredTool

MAX_TOOL_STEPS = 6


class StepCapReached(RuntimeError):
    """The model kept asking for tools until the step cap. The message lists the tools it called."""


@dataclass
class LoopResult:
    text: str
    steps: int
    tool_names: list[str] = field(default_factory=list)


def as_tools(*functions: Callable[..., Any]) -> dict[str, BaseTool]:
    """One LangChain tool per function, keyed by function name (names must be unique)."""
    tools: dict[str, BaseTool] = {}
    for fn in functions:
        description = (fn.__doc__ or "").strip()
        if inspect.iscoroutinefunction(fn):
            tool = StructuredTool.from_function(coroutine=fn, name=fn.__name__, description=description)
        else:
            tool = StructuredTool.from_function(func=fn, name=fn.__name__, description=description)
        if tool.name in tools:
            raise ValueError(f"duplicate tool name: {tool.name}")
        tools[tool.name] = tool
    return tools


async def _run_call(tools: dict[str, BaseTool], call: dict[str, Any]) -> str:
    tool = tools.get(call["name"])
    if tool is None:
        return json.dumps({"error": f"unknown tool {call['name']}"})
    try:
        result = await tool.ainvoke(call["args"])
    except Exception as exc:  # noqa: BLE001 - a tool failure is data for the model, not a crash of the loop
        return json.dumps({"error": f"{type(exc).__name__}: {exc}"})
    return result if isinstance(result, str) else json.dumps(result, default=str)


async def run_tool_loop(llm: BaseChatModel, tools: dict[str, BaseTool], question: str,
                        max_steps: int = MAX_TOOL_STEPS) -> LoopResult:
    if max_steps < 1:
        raise ValueError("max_steps must be at least 1")
    bound = llm.bind_tools(list(tools.values()))
    messages: list[BaseMessage] = [HumanMessage(content=question)]
    names: list[str] = []
    for step in range(1, max_steps + 1):
        reply = await bound.ainvoke(messages)
        messages.append(reply)
        if not reply.tool_calls:
            return LoopResult(text=str(reply.content).strip(), steps=step, tool_names=names)
        if step == max_steps:
            raise StepCapReached(f"no final answer after {max_steps} model steps; tools called: {names}")
        for call in reply.tool_calls:
            names.append(call["name"])
            messages.append(ToolMessage(content=await _run_call(tools, call), tool_call_id=call["id"]))
    raise StepCapReached("unreachable: the loop always returns or raises")  # pragma: no cover
