"""Pattern 6 calls the web tool only when retrieval is weak, and abstains when the web cannot help."""

import httpx

from app.config import RETRIEVAL_K
from app.patterns import corrective
from tests.fakes import DEFAULT_RESPONSES, ScriptedChatModel

IRRELEVANT = '{"relevant": false}'


class OutageWeb:
    def search(self, query, k=3):
        raise httpx.ConnectError("web search is down")


class GarbledWeb:
    def search(self, query, k=3):
        raise ValueError("Tavily response has no results list")


def test_web_is_not_called_when_the_evidence_is_strong(case, retriever, model, web):
    result = corrective.answer(case.question, retriever, model, web=web)
    assert web.calls == 0
    assert result.web_calls == 0


def test_web_is_called_once_when_retrieval_is_weak(case, retriever, web):
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "grade_chunk": IRRELEVANT})
    result = corrective.answer(case.question, retriever, model, web=web)
    assert web.calls == 1
    assert result.web_calls == 1
    assert any("fictional web note" in text for text in result.contexts)
    assert model.calls.count("grade_chunk") == RETRIEVAL_K


def test_weak_retrieval_without_a_web_tool_abstains(case, retriever):
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "grade_chunk": IRRELEVANT})
    result = corrective.answer(case.question, retriever, model, web=None)
    assert result.web_calls == 0
    assert result.abstained is True


def test_web_outage_abstains_instead_of_answering_from_nothing(case, retriever):
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "grade_chunk": IRRELEVANT})
    result = corrective.answer(case.question, retriever, model, web=OutageWeb())
    assert result.abstained is True
    assert any("web fallback failed" in step for step in result.steps)


def test_unreadable_web_reply_abstains_like_an_outage(case, retriever):
    model = ScriptedChatModel(responses={**DEFAULT_RESPONSES, "grade_chunk": IRRELEVANT})
    result = corrective.answer(case.question, retriever, model, web=GarbledWeb())
    assert result.abstained is True
    assert any("web fallback failed (ValueError)" in step for step in result.steps)
