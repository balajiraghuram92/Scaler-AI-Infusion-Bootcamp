"""Policy tests: deterministic chunks, per-user search, fail-closed answers. Offline: scripted model, fictional fixtures."""

import json
from pathlib import Path

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from app.policy.answer import answer_requirement
from app.policy.chunk import chunk_policy, window_text
from app.policy.store import InMemoryPolicyStore, PolicyChunk
from app.schemas import Requirement

POLICIES = Path(__file__).parent / "fixtures" / "policies"
DOCS = ["acceptable-use", "data-protection", "incident-response", "vendor-management"]
REQ_TLS = Requirement(
    requirement_id="REQ-01",
    text="Vendor encrypts customer data in transit",
    category="encryption",
    controls=["tls", "encrypt"],
)


def _chunks_for(user_id: str, docs: list[str]) -> list[PolicyChunk]:
    out: list[PolicyChunk] = []
    for doc in docs:
        out += chunk_policy(user_id, doc, (POLICIES / f"{doc}.md").read_text(encoding="utf-8"))
    return out


def _store_with(*chunk_lists: list[PolicyChunk]) -> InMemoryPolicyStore:
    store = InMemoryPolicyStore()
    for chunks in chunk_lists:
        store.add(chunks)
    return store


def _find(chunks: list[PolicyChunk], section_suffix: str) -> PolicyChunk:
    return next(c for c in chunks if c.section.endswith(section_suffix))


def _reply(verdict: str, clause_ids: list[str]) -> GenericFakeChatModel:
    body = json.dumps({"verdict": verdict, "clause_ids": clause_ids, "rationale": "Test rationale."})
    return GenericFakeChatModel(messages=iter([body]))


def test_chunking_is_deterministic_and_verbatim():
    text = (POLICIES / "data-protection.md").read_text(encoding="utf-8")
    first = chunk_policy("user-a", "data-protection", text)
    assert first == chunk_policy("user-a", "data-protection", text)
    assert len({c.chunk_id for c in first}) == len(first)
    clause = _find(first, "3.2 Encryption in transit")
    assert clause.chunk_id.startswith("data-protection#")
    assert clause.text in text
    assert "#" not in clause.text  # headings stay out of the body


def test_long_section_is_windowed_with_overlap():
    words = " ".join(f"w{i:03d}" for i in range(300))
    pieces = window_text(words, max_chars=200, overlap=40)
    assert len(pieces) > 2
    assert all(len(p) <= 200 and p in words for p in pieces)
    for prev, nxt in zip(pieces, pieces[1:]):
        assert nxt.split()[0] in prev  # the next piece starts inside the tail of the previous one


def test_user_b_never_sees_user_a_chunks():
    store = _store_with(_chunks_for("user-a", DOCS), _chunks_for("user-b", ["acceptable-use"]))
    assert store.search("user-b", "customer data encrypted in transit", k=5) == []
    hits_b = store.search("user-b", "administrator multi-factor authentication", k=5)
    assert hits_b and all(c.user_id == "user-b" for c in hits_b)
    hits_a = store.search("user-a", "customer data encrypted in transit", k=3)
    assert hits_a and all(c.user_id == "user-a" for c in hits_a)
    with pytest.raises(ValueError):
        store.search("", "customer data", k=3)


def test_cited_clause_outside_the_retrieved_set_is_unknown():
    all_chunks = _chunks_for("user-a", DOCS)
    store = _store_with(all_chunks)
    outside = _find(all_chunks, "4.1 Multi-factor authentication").chunk_id
    retrieved = {c.chunk_id for c in store.search("user-a", REQ_TLS.text, k=4)}
    assert outside not in retrieved  # precondition: the cited id really was not retrieved
    finding = answer_requirement(REQ_TLS, "user-a", model=_reply("met", [outside]), store=store)
    assert finding.verdict == "unknown"
    assert finding.citations == []


def test_met_without_a_citation_is_unknown():
    store = _store_with(_chunks_for("user-a", DOCS))
    finding = answer_requirement(REQ_TLS, "user-a", model=_reply("met", []), store=store)
    assert finding.verdict == "unknown"
    assert finding.citations == []


def test_valid_met_keeps_a_verbatim_quote():
    chunks = _chunks_for("user-a", DOCS)
    clause = _find(chunks, "3.2 Encryption in transit")
    finding = answer_requirement(REQ_TLS, "user-a", model=_reply("met", [clause.chunk_id]), store=_store_with(chunks))
    assert finding.verdict == "met"
    assert [c.quote for c in finding.citations] == ["We encrypt customer data in transit using TLS 1.2 or later."]
    assert finding.citations[0].quote in clause.text


def test_other_users_clauses_cannot_support_a_verdict():
    chunks = _chunks_for("user-a", DOCS)
    clause = _find(chunks, "3.2 Encryption in transit")
    finding = answer_requirement(REQ_TLS, "user-b", model=_reply("met", [clause.chunk_id]), store=_store_with(chunks))
    assert finding.verdict == "unknown"
    assert finding.citations == []


def test_non_json_reply_is_unknown():
    chunks = _chunks_for("user-a", DOCS)
    model = GenericFakeChatModel(messages=iter(["I think this is met."]))
    finding = answer_requirement(REQ_TLS, "user-a", model=model, store=_store_with(chunks))
    assert finding.verdict == "unknown"
    assert finding.citations == []
