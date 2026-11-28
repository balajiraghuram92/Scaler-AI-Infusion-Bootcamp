"""Agent tests (offline): the model calls a tool, reads the result, then answers. The step limit is six tool rounds."""

from __future__ import annotations

import asyncio

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.errors import GraphRecursionError

from app.agent.graph import MAX_TOOL_ROUNDS, ask_agent, build_agent


def test_agent_calls_check_stock_then_answers(fake_repo, make_model):
    model = make_model(
        [
            AIMessage(
                content="",
                tool_calls=[{"name": "check_stock", "args": {"sku": "SKU002"}, "id": "call_1"}],
            ),
            AIMessage(content="SKU002 has 40 units on hand, below its reorder point of 55. Order 55 now."),
        ]
    )
    agent = build_agent(model, fake_repo)

    result = asyncio.run(ask_agent(agent, "Should I reorder SKU002?"))

    assert result["tools_called"] == ["check_stock"]
    assert "55" in result["reply"]


def test_tool_result_reaches_the_model_as_a_tool_message(fake_repo, make_model):
    model = make_model(
        [
            AIMessage(
                content="",
                tool_calls=[{"name": "check_stock", "args": {"sku": "SKU002"}, "id": "call_1"}],
            ),
            AIMessage(content="Done."),
        ]
    )
    agent = build_agent(model, fake_repo)

    state = agent.invoke({"messages": [HumanMessage(content="Check SKU002")]})

    tool_messages = [m for m in state["messages"] if isinstance(m, ToolMessage)]
    assert len(tool_messages) == 1
    assert "40" in str(tool_messages[0].content)


def test_a_question_with_numbers_and_no_sku_uses_the_calculator(fake_repo, make_model):
    # The site's third example: 50 on hand, 8 a day, 5 days lead time. No database read is needed.
    model = make_model(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "calculate_reorder",
                        "args": {"current_inventory": 50, "avg_demand": 8, "lead_time": 5, "safety_stock": 0},
                        "id": "call_1",
                    }
                ],
            ),
            AIMessage(content="No reorder yet. About 1.2 days to go."),
        ]
    )
    agent = build_agent(model, fake_repo)

    result = asyncio.run(ask_agent(agent, "Inventory is 50, demand is 8 a day, lead time is 5 days. What do I do?"))

    assert result["tools_called"] == ["calculate_reorder"]
    assert fake_repo.reads == 0


def test_a_model_that_always_calls_a_tool_hits_the_step_limit(fake_repo, make_model):
    looping = [
        AIMessage(content="", tool_calls=[{"name": "check_stock", "args": {"sku": "SKU001"}, "id": f"call_{i}"}])
        for i in range(20)  # more scripted replies than six tool rounds can use
    ]
    agent = build_agent(make_model(looping), fake_repo)

    with pytest.raises(GraphRecursionError):
        asyncio.run(ask_agent(agent, "keep checking SKU001 forever"))

    assert fake_repo.reads == MAX_TOOL_ROUNDS  # exactly six tool rounds ran before the limit stopped the loop
