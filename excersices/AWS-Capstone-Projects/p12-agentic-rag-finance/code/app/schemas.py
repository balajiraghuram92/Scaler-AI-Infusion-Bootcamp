"""Shared contracts. Every pattern returns the same Result. Model JSON is validated into the models in app/llm/outputs.py."""

from pydantic import BaseModel, Field


class Document(BaseModel):
    doc_id: str  # file stem, for example "trade-surveillance-policy"
    title: str
    domain: str  # from the front matter; used for routing
    text: str


class Chunk(BaseModel):
    chunk_id: str  # "<doc_id>#<n>" for policies, "web:<n>" for web results
    doc_id: str  # stem-style id: the policy file stem, or "web-<n>" for a web result
    title: str
    domain: str
    text: str
    url: str = ""  # source URL for web chunks; "" for policy chunks


class RetrievedChunk(BaseModel):
    chunk: Chunk
    score: float  # fused RRF score; higher is better


class Result(BaseModel):
    pattern: str
    question: str
    answer: str
    citations: list[str] = Field(default_factory=list)
    unknown_citations: list[str] = Field(default_factory=list)  # cited ids not in the retrieved context
    unsupported_figures: list[str] = Field(default_factory=list)  # numbers in the answer that no context contains
    contexts: list[str] = Field(default_factory=list)  # chunk texts the answer was written from
    steps: list[str] = Field(default_factory=list)  # readable trace of what the pattern did
    llm_calls: int = 0
    retrieval_calls: int = 0
    web_calls: int = 0
    est_input_tokens: int = 0  # estimate: characters / TOKEN_CHARS, until the live run records provider usage
    est_output_tokens: int = 0
    abstained: bool = False

    @property
    def citations_valid(self) -> bool:
        """Deterministic citation gate: every cited id must be a chunk id in the retrieved context."""
        return not self.unknown_citations


class QuestionCase(BaseModel):
    case_id: str
    question: str
    expected_doc_ids: list[str]
    key_facts: list[str]
    note: str = ""
