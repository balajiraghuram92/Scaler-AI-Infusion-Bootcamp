"""LLM reranker in the style of LlamaIndex LLMRerank: score candidates in batches, keep the best top_n.
The model only scores. Plain Python sorts, cuts and drops anything it cannot match to a candidate id."""

from collections.abc import Callable

from app.config import RERANK_BATCH
from app.llm.outputs import RerankScores
from app.llm.prompts_agent import rerank_prompt
from app.schemas import Chunk

AskJson = Callable[[str, type[RerankScores]], RerankScores | None]


def _score_batch(question: str, batch: list[Chunk], ask_json: AskJson, notes: list[str]) -> dict[str, int]:
    parsed = ask_json(rerank_prompt(question, batch), RerankScores)
    if parsed is None:  # fail closed: a batch with no readable scores contributes nothing
        notes.append(f"rerank batch of {len(batch)} gave no usable scores; its chunks are dropped")
        return {}
    wanted = {chunk.chunk_id for chunk in batch}
    return {score.chunk_id: score.relevance for score in parsed.scores if score.chunk_id in wanted}


def rerank(
    question: str, chunks: list[Chunk], ask_json: AskJson, top_n: int, batch_size: int = RERANK_BATCH
) -> tuple[list[Chunk], list[str]]:
    """Return the top_n chunks by relevance (ties keep the original order) and a trace of what happened."""
    if top_n < 1 or batch_size < 1:
        raise ValueError("top_n and batch_size must be at least 1")
    notes: list[str] = []
    scored: list[tuple[int, int, Chunk]] = []  # (relevance, original position, chunk)
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        scores = _score_batch(question, batch, ask_json, notes)
        for offset, chunk in enumerate(batch):
            if chunk.chunk_id in scores:
                scored.append((scores[chunk.chunk_id], start + offset, chunk))
    scored.sort(key=lambda item: (-item[0], item[1]))
    kept = [chunk for _, _, chunk in scored[:top_n]]
    notes.append(f"rerank kept {[c.chunk_id for c in kept]} of {len(chunks)} candidates")
    return kept, notes
