"""No-key simulator (site step 0): the real graph, with rule-based stand-ins for the model and web search.

Needs no API key, no network and no model server. Routing, grading, the citation check and the loop are the
production code. Only the replies come from the rules in RulesChatModel, and the rules are simple on purpose.
Run it first to see the five steps. It is a learning tool, not a quality test.
"""

import json
import re
import sys
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from app.core.config import Settings
from app.core.text import content_terms, coverage
from app.graph.build import build_agent_graph
from app.graph.deps import Deps
from app.graph.runner import AnswerResult, answer_question, journey_line
from app.ingest.ingest import ingest_document
from app.ingest.readers import reader_for
from app.retrieval.memory_store import MemoryChunkStore
from app.tools.web_search import WebResult

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
DOC = FIXTURES / "ardenvale_handbook.md"
WEB_RESULTS = FIXTURES / "web_results.json"
DEFAULT_QUESTIONS = ("How much is overtime for a Mark II bike?", "Who won the 1998 chess championship?")
WEB_WORDS = ("weather", "today", "latest", "yesterday", "who won", "news", "price")
_ROLE = re.compile(r"\[role=([a-z_]+)\]")
_QUESTION = re.compile(r"^Question: (.*)$", re.MULTILINE)
_PASSAGE = re.compile(r'<passage id="([^"]+)">\n(.*?)\n</passage>', re.DOTALL)


class RulesChatModel(BaseChatModel):
    """Answers each role with a simple rule. Not a language model: it reads the role tag and the payload."""

    @property
    def _llm_type(self) -> str:
        return "rules-simulator"

    def _generate(self, messages: list[BaseMessage], stop: Any = None, run_manager: Any = None, **kwargs: Any) -> ChatResult:
        found = _ROLE.search(str(messages[0].content))
        if not found:
            raise ValueError("the simulator needs a [role=...] tag in the system message")
        text = _reply(found.group(1), str(messages[-1].content))
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])


def _reply(role: str, payload: str) -> str:
    match = _QUESTION.search(payload)
    # The router and direct roles get the bare question as payload; the other roles prefix it with "Question: ".
    question = match.group(1) if match else payload.strip()
    if role == "router":
        route = "web" if any(word in question.lower() for word in WEB_WORDS) else "pdf"
        return json.dumps({"route": route, "reason": "rule: time-sensitive words mean web"})
    if role == "direct":
        return "Hello. I answer questions about the Ardenvale rider handbook."
    if role == "doc_grader":
        passage_text = _PASSAGE.search(payload).group(2)  # type: ignore[union-attr]
        shares = coverage(content_terms(question), passage_text) > 0
        return json.dumps({"verdict": "yes" if shares else "no", "reason": "rule: shares a word"})
    if role == "generator":
        passages = _PASSAGE.findall(payload)
        if not passages:
            return json.dumps({"claims": []})
        cid, text = passages[0]
        sentence = text.split(". ")[0].rstrip(".") + "."
        return json.dumps({"claims": [{"text": sentence, "cites": [cid]}]})
    if role in ("grounding", "answer_grader"):
        return json.dumps({"verdict": "yes", "reason": "rule: always yes in the simulator"})
    raise ValueError(f"the simulator has no rule for role {role!r}")


class CannedWebSearch:
    """Offline stand-in for Tavily: returns the fictional result file. No network."""

    def search(self, query: str) -> list[WebResult]:
        return [WebResult(**row) for row in json.loads(WEB_RESULTS.read_text(encoding="utf-8"))]


def simulate(question: str) -> AnswerResult:
    store = MemoryChunkStore()
    ingest_document(DOC, reader_for(DOC), store)
    llm = RulesChatModel()
    deps = Deps(llm=llm, fast_llm=llm, store=store, web=CannedWebSearch(), settings=Settings())
    return answer_question(build_agent_graph(deps), question)


def main(argv: list[str] | None = None) -> int:
    for question in argv or list(DEFAULT_QUESTIONS):
        result = simulate(question)
        print(f"QUESTION: {question}")
        print(f"JOURNEY : {journey_line(result)}")
        print(f"TRACE   : {' > '.join(result.trace)}")
        print(f"REPLY   : {result.reply}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
