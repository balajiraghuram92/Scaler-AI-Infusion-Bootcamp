"""The docs-tutor agent: one chat model, two tools, memory per thread. Decision: ADR-004.

LangChain 1.x create_agent builds the loop (model -> tools -> model until no more tool calls).
Middleware:
- dynamic_prompt rebuilds the system prompt from this turn's selected sources;
- ToolCallLimitMiddleware caps run_kb_command calls per question (KB_COMMAND_LIMIT).
The checkpointer keeps the history per thread_id. v1 uses InMemorySaver; the Postgres
checkpointer is extension phase E9.

No `from __future__ import annotations` here: dynamic_prompt reads the annotation at runtime.
"""

from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, ToolCallLimitMiddleware, dynamic_prompt
from langgraph.checkpoint.memory import InMemorySaver

from app.agent.prompts import build_system_prompt
from app.agent.tools import TutorContext, make_tools
from app.docs_config import KB_COMMAND_LIMIT


def build_agent(model, retriever, kb_root: Path, checkpointer=None):
    """Compile the agent. `model` is a LangChain chat model that supports bind_tools."""
    tools = make_tools(retriever, kb_root)

    @dynamic_prompt
    def tutor_prompt(request: ModelRequest) -> str:
        return build_system_prompt(tuple(request.runtime.context.sources))

    return create_agent(
        model=model,
        tools=tools,
        middleware=[
            tutor_prompt,
            ToolCallLimitMiddleware(tool_name="run_kb_command", run_limit=KB_COMMAND_LIMIT),
        ],
        context_schema=TutorContext,
        checkpointer=checkpointer if checkpointer is not None else InMemorySaver(),
    )
