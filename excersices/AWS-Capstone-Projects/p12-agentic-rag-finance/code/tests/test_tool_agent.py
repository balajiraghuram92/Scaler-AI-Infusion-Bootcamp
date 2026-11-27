"""Pattern 9, the tool-using agent, on the site's Acme corpus. The model is scripted, so these tests check control flow:
which tools run, the step cap, rejected actions, the calculator's evidence, and the gates on the final answer."""

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.config import AGENT_MAX_STEPS
from app.ingest.chunking import chunk_corpus
from app.patterns.tool_agent import answer
from app.retrieval.build import build_retriever
from tests.fakes import ScriptedChatModel

SEARCH_POLICY = '{"action": "search", "domain": "firm_risk_policy", "query": "quick ratio minimum"}'
SEARCH_CALL = '{"action": "search", "domain": "q3_earnings_call", "query": "Q3 quick ratio"}'
ANSWER = '{"action": "answer"}'


@pytest.fixture
def acme_retriever(acme_docs):
    return build_retriever(acme_docs, DeterministicFakeEmbedding(size=32))


def _chunk_id(docs, needle: str, doc_id: str) -> str:
    for chunk in chunk_corpus(docs):
        if chunk.doc_id == doc_id and needle in chunk.text:
            return chunk.chunk_id
    raise AssertionError(f"no chunk of {doc_id} contains {needle!r}")


def test_agent_searches_two_sources_then_answers_with_citations(acme_docs, acme_case, acme_retriever):
    policy_id = _chunk_id(acme_docs, "2.1 Quick ratio", "firm_risk_policy")
    call_id = _chunk_id(acme_docs, "quick ratio at quarter-end", "acme_earnings_call_q3")
    text = f"Yes. The Q3 quick ratio is 1.18 [{call_id}], above the 1.00 minimum [{policy_id}]."
    model = ScriptedChatModel(responses={"agent_step": [SEARCH_POLICY, SEARCH_CALL, ANSWER], "answer": text})
    result = answer(acme_case.question, acme_retriever, model)
    assert any(step.startswith("search[firm_risk_policy]") for step in result.steps)
    assert any(step.startswith("search[q3_earnings_call]") for step in result.steps)
    assert result.retrieval_calls == 2
    assert result.llm_calls == 4  # three steps and one answer
    assert result.abstained is False
    assert result.unsupported_figures == []  # 1.18 and 1.00 both appear in the context
    assert result.citations_valid


def test_the_step_cap_writes_an_incomplete_answer_when_its_figures_are_in_the_evidence(acme_case, acme_retriever):
    draft = "The Q3 quick ratio is still missing from the evidence, so this answer is incomplete."
    model = ScriptedChatModel(responses={"agent_step": SEARCH_POLICY, "answer": draft})
    result = answer(acme_case.question, acme_retriever, model)
    assert result.llm_calls == AGENT_MAX_STEPS + 1  # the step budget plus one answer call after the cap
    assert result.retrieval_calls == AGENT_MAX_STEPS
    assert result.answer.startswith("INCOMPLETE:")
    assert result.abstained is False
    assert any("step cap" in step for step in result.steps)


def test_the_step_cap_abstains_when_the_draft_has_a_figure_no_evidence_contains(acme_case, acme_retriever):
    # 1.25 is NOT used here: the policy's section 2.2 contains it ("Below 1.25"), so it is supported evidence.
    # 1.31 appears nowhere in the corpus, so the figure gate must catch it.
    model = ScriptedChatModel(responses={"agent_step": SEARCH_POLICY, "answer": "The Q3 quick ratio is 1.31."})
    result = answer(acme_case.question, acme_retriever, model)
    assert result.abstained is True  # the figure gate beats the cap's best-effort answer (site: fail safe)
    assert result.unsupported_figures == ["1.31"]


def test_the_step_cap_with_no_evidence_abstains_without_a_draft_call(acme_case, acme_retriever):
    bad = '{"action": "search", "domain": "made_up_domain", "query": "quick ratio"}'
    model = ScriptedChatModel(responses={"agent_step": bad})
    result = answer(acme_case.question, acme_retriever, model)
    assert result.llm_calls == AGENT_MAX_STEPS  # no answer call: there is nothing to draft from
    assert result.abstained is True


def test_a_domain_outside_the_corpus_is_rejected_without_a_search(acme_case, acme_retriever):
    bad = '{"action": "search", "domain": "made_up_domain", "query": "quick ratio"}'
    model = ScriptedChatModel(responses={"agent_step": [bad, ANSWER]})
    result = answer(acme_case.question, acme_retriever, model)
    assert result.retrieval_calls == 0
    assert any("rejected search" in step for step in result.steps)
    assert result.abstained is True  # no evidence, so no answer call


def test_an_unreadable_action_stops_the_loop(acme_case, acme_retriever):
    model = ScriptedChatModel(responses={"agent_step": "I think we should search the policy"})
    result = answer(acme_case.question, acme_retriever, model)
    assert result.llm_calls == 1
    assert any("unreadable action" in step for step in result.steps)
    assert result.abstained is True


def test_the_calculator_result_is_evidence_that_can_be_cited(acme_case, acme_retriever):
    calc = (
        '{"action": "calculate", "name": "quick_ratio", "current_assets": 498.0, '
        '"inventories": 119.8, "current_liabilities": 307.4}'
    )
    model = ScriptedChatModel(
        responses={"agent_step": [calc, ANSWER], "answer": "The year-end quick ratio was 1.23 [calc:1]."}
    )
    result = answer(acme_case.question, acme_retriever, model)
    assert result.citations == ["calc:1"]
    assert result.citations_valid
    assert result.unsupported_figures == []
    assert any("quick ratio = (498.0 - 119.8) / 307.4 = 1.23" in step for step in result.steps)


def test_a_calculation_with_a_missing_input_is_rejected(acme_case, acme_retriever):
    calc = '{"action": "calculate", "name": "quick_ratio", "current_assets": 498.0, "current_liabilities": 307.4}'
    model = ScriptedChatModel(responses={"agent_step": [calc, ANSWER]})
    result = answer(acme_case.question, acme_retriever, model)
    assert any("calculation rejected" in step for step in result.steps)
    assert result.abstained is True


def test_zero_steps_is_rejected(acme_case, acme_retriever):
    model = ScriptedChatModel(responses={"agent_step": ANSWER})
    with pytest.raises(ValueError, match="max_steps"):
        answer(acme_case.question, acme_retriever, model, max_steps=0)


def test_the_chunks_of_the_acme_question_are_in_the_corpus(acme_docs):
    assert {c.doc_id for c in chunk_corpus(acme_docs)} == {
        "acme_10k_excerpt",
        "acme_earnings_call_q3",
        "firm_risk_policy",
    }
