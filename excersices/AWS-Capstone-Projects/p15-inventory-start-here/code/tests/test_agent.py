"""Agent test (offline): the model calls check_stock, reads the result, then answers."""

from __future__ import annotations

import asyncio

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.errors import GraphRecursionError

from app.agent.graph import ask_agent, build_agent


def test_agent_calls_check_stock_then_answers(fake_repo, make_model):
    model = make_model(
        [
            AIMessage(
                content="",
                tool_calls=[{"name": "check_stock", "args": {"sku": "FX-001"}, "id": "call_1"}],
            ),
            AIMessage(content="FX-001 has 14 units on hand, below its reorder point of 20."),
        ]
    )
    agent = build_agent(model, fake_repo)

    result = asyncio.run(ask_agent(agent, "How many cable reels are left?"))

    assert result["tools_called"] == ["check_stock"]
    assert "14" in result["reply"]


def test_tool_result_reaches_the_model_as_a_tool_message(fake_repo, make_model):
    model = make_model(
        [
            AIMessage(
                content="",
                tool_calls=[{"name": "check_stock", "args": {"sku": "FX-001"}, "id": "call_1"}],
            ),
            AIMessage(content="Done."),
        ]
    )
    agent = build_agent(model, fake_repo)

    state = agent.invoke({"messages": [HumanMessage(content="Check FX-001")]})

    tool_messages = [m for m in state["messages"] if isinstance(m, ToolMessage)]
    assert len(tool_messages) == 1
    assert "14" in str(tool_messages[0].content)


def test_a_model_that_always_calls_a_tool_hits_the_step_limit(fake_repo, make_model):
    looping = [
        AIMessage(content="", tool_calls=[{"name": "check_stock", "args": {"sku": "FX-001"}, "id": f"call_{i}"}])
        for i in range(20)  # more scripted replies than the 10-step limit can use
    ]
    agent = build_agent(make_model(looping), fake_repo)

    with pytest.raises(GraphRecursionError):
        asyncio.run(ask_agent(agent, "keep checking FX-001 forever"))
