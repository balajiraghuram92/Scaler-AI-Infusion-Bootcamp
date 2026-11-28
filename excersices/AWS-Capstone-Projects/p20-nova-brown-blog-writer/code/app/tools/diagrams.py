"""Diagram requests in the guideline become Mermaid blocks. Requests are generated in parallel, before writing."""

from __future__ import annotations

import asyncio
import re

from langchain_core.messages import HumanMessage
from langchain_core.runnables import Runnable

REQUEST_RE = re.compile(r"^.*generate mermaid diagram.*$", re.IGNORECASE | re.MULTILINE)
MERMAID_KINDS = ("graph", "flowchart", "sequenceDiagram", "classDiagram", "stateDiagram", "erDiagram")


def find_diagram_requests(guideline: str) -> list[str]:
    return [match.group(0).strip() for match in REQUEST_RE.finditer(guideline)]


def clean_mermaid(reply: str) -> str:
    code = reply.strip()
    if code.startswith("```"):
        code = code.strip("`").removeprefix("mermaid").strip()
    if not code.startswith(MERMAID_KINDS):
        raise ValueError(f"Diagram reply is not Mermaid code: starts with '{code[:20]}'.")
    return code


async def generate_diagram(request: str, llm: Runnable) -> str:
    prompt = (
        f"Write one Mermaid diagram for this request: {request}\n"
        f"Reply with Mermaid code only. Start with one of: {', '.join(MERMAID_KINDS)}."
    )
    reply = await llm.ainvoke([HumanMessage(content=prompt)])
    return f"```mermaid\n{clean_mermaid(str(reply.content))}\n```"


async def generate_diagrams(requests: list[str], llm: Runnable) -> list[str]:
    """All requests run at once. asyncio.gather keeps the output in the same order as the requests."""
    return list(await asyncio.gather(*(generate_diagram(request, llm) for request in requests)))
