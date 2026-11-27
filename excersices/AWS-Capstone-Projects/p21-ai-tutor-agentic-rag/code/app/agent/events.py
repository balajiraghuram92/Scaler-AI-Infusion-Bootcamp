"""Turn one agent run into UI events: tool-call, tool-result, text-delta, sources, finish.

agent.astream(stream_mode=["messages", "updates"]) gives two interleaved streams:
- "messages": one chunk per generated token -> text-delta;
- "updates": each finished node -> the model's tool calls (tool-call) and the tool results
  (tool-result). The citations on each ToolMessage are collected for the sources event.
"""

from collections.abc import AsyncIterator
from typing import Any

from langchain_core.messages import AIMessage, AIMessageChunk, ToolMessage

from app.agent.tools import TutorContext

PREVIEW_CHARS = 300


async def stream_turn(
    agent: Any,
    message: str,
    thread_id: str,
    sources: list[str],
) -> AsyncIterator[dict]:
    citations: dict[str, dict] = {}  # url -> citation, de-duplicated in order of first use
    async for mode, data in agent.astream(
        {"messages": [{"role": "user", "content": message}]},
        config={"configurable": {"thread_id": thread_id}},
        context=TutorContext(sources=tuple(sources)),
        stream_mode=["messages", "updates"],
    ):
        if mode == "messages":
            chunk, _metadata = data
            if isinstance(chunk, (AIMessageChunk, AIMessage)) and chunk.text:
                yield {"type": "text-delta", "delta": chunk.text}
            continue
        for update in data.values():  # mode == "updates": {node_name: update}
            if not isinstance(update, dict):
                continue
            for msg in update.get("messages", []):
                if isinstance(msg, AIMessage) and msg.tool_calls:
                    for call in msg.tool_calls:
                        yield {"type": "tool-call", "id": call["id"],
                               "name": call["name"], "args": call["args"]}
                elif isinstance(msg, ToolMessage):
                    for citation in msg.artifact or []:
                        citations.setdefault(citation["url"], citation)
                    yield {"type": "tool-result", "id": msg.tool_call_id,
                           "name": msg.name, "preview": str(msg.content)[:PREVIEW_CHARS]}
    yield {"type": "sources", "sources": list(citations.values())}
    yield {"type": "finish"}
