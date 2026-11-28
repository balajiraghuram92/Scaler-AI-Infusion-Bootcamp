"""Phase 8 reference: the provider's hosted web search, called through the LangChain chat model.

The agent's web_search tool is NOT this module. It is app/tools/search.py (Tavily, wired into dispatch.py).
This module is an alternative, LIVE ONLY, FLAGGED. Not wired into dispatch.py or the JSON action protocol, and no live run has been made.
The offline suite tests only extract_answer(), the part that reads the reply. Before the first live run, check:
1. HOSTED_WEB_SEARCH["type"] against the provider's current docs (the Anthropic version string changes over time).
2. The block shapes in extract_answer() against a real reply (print message.content once).
"""

from __future__ import annotations

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage

# Hosted tool definition for ChatAnthropic.bind_tools(). Verify the type string on first install.
HOSTED_WEB_SEARCH = {"type": "web_search_20250305", "name": "web_search", "max_uses": 3}


@dataclass(frozen=True)
class Citation:
    title: str
    url: str


@dataclass(frozen=True)
class WebAnswer:
    text: str
    citations: tuple[Citation, ...]


def ask_with_web_search(llm: BaseChatModel, question: str) -> WebAnswer:
    """One model call with the hosted search tool. The model searches by itself; we read the answer and its sources."""
    if not question.strip():
        raise ValueError("web search needs a question")
    message = llm.bind_tools([HOSTED_WEB_SEARCH]).invoke(question)
    return extract_answer(message)


def extract_answer(message: AIMessage) -> WebAnswer:
    """Keep the text, and the URLs that the text cites. Search results that were not cited are left out."""
    content = message.content
    if isinstance(content, str):
        return WebAnswer(content.strip(), ())
    texts: list[str] = []
    cited: list[Citation] = []
    for block in content:
        if not isinstance(block, dict) or block.get("type") != "text":
            continue  # server_tool_use and search result blocks are not answer text
        texts.append(block.get("text", ""))
        for citation in block.get("citations") or []:
            url = citation.get("url") if isinstance(citation, dict) else None
            if url:
                cited.append(Citation(title=citation.get("title", ""), url=url))
    unique = tuple(dict.fromkeys(cited))  # keep the first order, drop repeats
    return WebAnswer(text="".join(texts).strip(), citations=unique)
