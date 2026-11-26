"""Question answering: retrieve, rerank, generate, cite, then measure tokens, cost and time."""

import logging

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel

from app.answer.citations import extract_citations
from app.answer.prompt import REFUSAL, build_answer_prompt
from app.cost import Pricing, Usage, add_usage, invoke_with_usage, query_cost_usd
from app.obs import StageTimer, log_event
from app.retrieval.bm25 import Bm25Index
from app.retrieval.hybrid import fuse_hits
from app.retrieval.reranker import Reranker
from app.retrieval.store import ChunkStore
from app.schemas import AnswerResult, Chunk, Citation
from app.security.injection import sanitize_text
from app.tenant import check_tenant_id


class RagService:
    def __init__(
        self,
        store: ChunkStore,
        embeddings: Embeddings,
        reranker: Reranker,
        llm: BaseChatModel,
        pricing: Pricing,
        candidate_k: int = 10,
        rrf_k: int = 60,
    ) -> None:
        self._store = store
        self._embeddings = embeddings
        self._reranker = reranker
        self._llm = llm
        self._pricing = pricing
        self._candidate_k = candidate_k
        self._rrf_k = rrf_k

    def retrieve(self, tenant_id: str, question: str, k: int, timer: StageTimer | None = None) -> list[Chunk]:
        """Hybrid retrieval only: vector search, BM25, then RRF. No LLM call."""
        check_tenant_id(tenant_id)
        timer = timer or StageTimer()
        depth = max(k, self._candidate_k)
        with timer.stage("embed_query"):
            vector = self._embeddings.embed_query(question)
        with timer.stage("retrieve_vector"):
            vector_hits = self._store.vector_search(tenant_id, vector, depth)
        with timer.stage("retrieve_keyword"):
            keyword_hits = Bm25Index(self._store.list_chunks(tenant_id)).search(question, depth)
        with timer.stage("fuse_rrf"):
            return fuse_hits(vector_hits, keyword_hits, limit=k, rrf_k=self._rrf_k)

    def ask(self, tenant_id: str, question: str, top_k: int = 3) -> AnswerResult:
        check_tenant_id(tenant_id)
        timer = StageTimer()
        usage = Usage()
        candidates = self.retrieve(tenant_id, question, k=self._candidate_k, timer=timer)
        if not candidates:
            return self._finish(tenant_id, question, REFUSAL, [], 0, 0, False, usage, timer)

        # Sanitize before the reranker too, so no model prompt carries instruction-like lines.
        candidates, stripped = self._sanitize(tenant_id, candidates)
        with timer.stage("rerank"):
            outcome = self._reranker.rerank(question, candidates, top_n=top_k)
        usage = add_usage(usage, outcome.usage)
        sources = [(f"S{number}", chunk) for number, chunk in enumerate(outcome.chunks, start=1)]

        with timer.stage("generate"):
            raw, gen_usage = invoke_with_usage(self._llm, build_answer_prompt(question, sources))
        usage = add_usage(usage, gen_usage)

        answer, citations = extract_citations(raw, dict(sources))
        if not citations:
            return self._finish(tenant_id, question, REFUSAL, [], len(candidates), stripped, outcome.fallback, usage, timer)
        return self._finish(tenant_id, question, answer, citations, len(candidates), stripped, outcome.fallback, usage, timer)

    def _sanitize(self, tenant_id: str, chunks: list[Chunk]) -> tuple[list[Chunk], int]:
        cleaned: list[Chunk] = []
        stripped = 0
        for chunk in chunks:
            text, removed = sanitize_text(chunk.text)
            for line in removed:
                log_event(
                    "injection_line_stripped",
                    log_level=logging.WARNING,
                    stage="answer",
                    tenant_id=tenant_id,
                    doc_id=chunk.doc_id,
                    line=line,
                )
            stripped += len(removed)
            cleaned.append(chunk.model_copy(update={"text": text}))
        return cleaned, stripped

    def _finish(
        self,
        tenant_id: str,
        question: str,
        answer: str,
        citations: list[Citation],
        candidates: int,
        stripped: int,
        fallback: bool,
        usage: Usage,
        timer: StageTimer,
    ) -> AnswerResult:
        cost = query_cost_usd(usage, self._pricing)
        result = AnswerResult(
            answer=answer,
            grounded=bool(citations),
            citations=citations,
            candidates=candidates,
            injection_lines_stripped=stripped,
            reranker_fallback=fallback,
            tokens_in=usage.tokens_in,
            tokens_out=usage.tokens_out,
            token_source=usage.source,
            cost_usd=cost,
            stage_ms=dict(timer.ms),
        )
        log_event(
            "ask_completed",
            tenant_id=tenant_id,
            question_chars=len(question),
            grounded=result.grounded,
            citations=len(citations),
            candidates=candidates,
            reranker_fallback=fallback,
            injection_lines_stripped=stripped,
            tokens_in=usage.tokens_in,
            tokens_out=usage.tokens_out,
            token_source=usage.source,
            cost_usd=str(cost),
            stage_ms=result.stage_ms,
        )
        return result
