"""Question answering: retrieve, rerank, generate, cite, then measure tokens, cost and time.

Every call carries the caller's access groups. The default is public only, which fails closed.
A grounded answer is cached under (tenant, groups, index version). The index version hashes the chunks the
caller can see, so deleting or editing a document makes every answer built from it unreachable.
"""

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel

from app.access import PUBLIC, check_groups
from app.answer.cache import CacheScope, SemanticCache, index_version
from app.answer.citations import extract_citations
from app.answer.prompt import REFUSAL, build_answer_prompt
from app.answer.result import build_result, from_cache, new_trace_id
from app.answer.sanitize import sanitize_chunks
from app.cost import Pricing, Usage, add_usage, invoke_with_usage
from app.obs import StageTimer
from app.retrieval.bm25 import Bm25Index
from app.retrieval.hybrid import fuse_hits
from app.retrieval.reranker import Reranker
from app.retrieval.store import ChunkStore
from app.schemas import AnswerResult, Chunk, Citation
from app.tenant import check_tenant_id

PUBLIC_ONLY = frozenset({PUBLIC})


class RagService:
    def __init__(
        self,
        store: ChunkStore,
        embeddings: Embeddings,
        embedding_model: str,
        reranker: Reranker,
        llm: BaseChatModel,
        pricing: Pricing,
        candidate_k: int = 10,
        rrf_k: int = 60,
        cache: SemanticCache[AnswerResult] | None = None,
    ) -> None:
        if not embedding_model.strip():
            raise ValueError("embedding_model must name the model that makes the query vectors")
        self._store = store
        self._embeddings = embeddings
        self._model = embedding_model
        self._reranker = reranker
        self._llm = llm
        self._pricing = pricing
        self._candidate_k = candidate_k
        self._rrf_k = rrf_k
        self._cache = cache

    def retrieve(
        self,
        tenant_id: str,
        question: str,
        k: int,
        groups: frozenset[str] = PUBLIC_ONLY,
        include_archived: bool = False,
        timer: StageTimer | None = None,
    ) -> list[Chunk]:
        """Hybrid retrieval only: vector search, BM25, then RRF. No LLM call."""
        check_tenant_id(tenant_id)
        check_groups(groups)
        timer = timer or StageTimer()
        with timer.stage("embed_query"):
            vector = self._embeddings.embed_query(question)
        visible = self._visible(tenant_id, groups, include_archived, timer)
        return self._rank(tenant_id, question, vector, visible, k, groups, include_archived, timer)

    def ask(
        self,
        tenant_id: str,
        question: str,
        top_k: int = 3,
        groups: frozenset[str] = PUBLIC_ONLY,
        include_archived: bool = False,
    ) -> AnswerResult:
        check_tenant_id(tenant_id)
        check_groups(groups)
        trace_id = new_trace_id()
        timer = StageTimer()
        usage = Usage()
        with timer.stage("embed_query"):
            vector = self._embeddings.embed_query(question)
        visible = self._visible(tenant_id, groups, include_archived, timer)
        version = f"{int(include_archived)}-{index_version(c.chunk_id for c in visible)}"
        scope = CacheScope(tenant_id, groups, version)
        if self._cache is not None:
            cached = self._cache.get(scope, vector)
            if cached is not None:
                return from_cache(cached, trace_id, tenant_id, question, timer.ms)
        candidates = self._rank(tenant_id, question, vector, visible, self._candidate_k, groups, include_archived, timer)
        if not candidates:
            return self._finish(trace_id, tenant_id, question, REFUSAL, [], 0, 0, False, usage, timer)

        # Sanitize before the reranker too, so no model prompt carries instruction-like lines.
        candidates, stripped = sanitize_chunks(tenant_id, candidates, trace_id)
        with timer.stage("rerank"):
            outcome = self._reranker.rerank(question, candidates, top_n=top_k)
        usage = add_usage(usage, outcome.usage)
        sources = [(f"S{number}", chunk) for number, chunk in enumerate(outcome.chunks, start=1)]

        with timer.stage("generate"):
            raw, gen_usage = invoke_with_usage(self._llm, build_answer_prompt(question, sources))
        usage = add_usage(usage, gen_usage)

        answer, citations = extract_citations(raw, dict(sources))
        if not citations:
            answer, citations = REFUSAL, []
        result = self._finish(
            trace_id, tenant_id, question, answer, citations, len(candidates), stripped, outcome.fallback, usage, timer
        )
        if self._cache is not None and result.grounded:
            self._cache.put(scope, vector, result)  # refusals are not cached: they can be retried later
        return result

    def _visible(self, tenant_id: str, groups: frozenset[str], include_archived: bool, timer: StageTimer) -> list[Chunk]:
        with timer.stage("list_visible"):
            return self._store.list_chunks(tenant_id, groups, include_archived)

    def _rank(
        self,
        tenant_id: str,
        question: str,
        vector: list[float],
        visible: list[Chunk],
        k: int,
        groups: frozenset[str],
        include_archived: bool,
        timer: StageTimer,
    ) -> list[Chunk]:
        depth = max(k, self._candidate_k)
        with timer.stage("retrieve_vector"):
            vector_hits = self._store.vector_search(tenant_id, vector, depth, groups, self._model, include_archived)
        with timer.stage("retrieve_keyword"):
            keyword_hits = Bm25Index(visible).search(question, depth)
        with timer.stage("fuse_rrf"):
            return fuse_hits(vector_hits, keyword_hits, limit=k, rrf_k=self._rrf_k)

    def _finish(
        self,
        trace_id: str,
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
        return build_result(
            self._pricing, trace_id, tenant_id, question, answer, citations,
            candidates, stripped, fallback, usage, timer.ms,
        )
