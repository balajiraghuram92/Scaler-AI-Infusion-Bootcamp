"""Tunable limits. Every agentic loop reads its cap from here, so the tests can assert the cap."""

from decimal import Decimal

ABSTAIN_TOKEN = "INSUFFICIENT_EVIDENCE"  # the model replies with this when the context cannot answer

CHUNK_MAX_CHARS = 500  # soft cap per chunk; paragraphs are packed up to this size
RETRIEVAL_K = 4        # chunks returned by one search
CANDIDATE_POOL = 10    # candidates taken from each signal (BM25, vector) before fusion
RRF_K = 60             # reciprocal rank fusion damping constant (rank starts at 0, as on the site)

MAX_QUERIES = 3        # pattern 3 rewrites and pattern 8 plan steps
MAX_HOPS = 3           # pattern 4 sub-questions
HOP_K = 2              # pattern 4 chunks per hop
MAX_ATTEMPTS = 3       # pattern 5: first try plus two retries
MIN_RELEVANT = 1       # pattern 6: fewer relevant chunks than this counts as weak retrieval
WEB_K = 3              # pattern 6: web results per fallback
MAX_REVISIONS = 1      # pattern 8: writer revisions after a failed check
AGENT_MAX_STEPS = 8    # pattern 9: model steps (search or calculate); at the cap, an INCOMPLETE answer only if the figure gate passes
RERANK_POOL = 6        # pattern 10: hybrid candidates handed to the reranker (site: top 6)
RERANK_TOP_N = 2       # pattern 10: chunks the reranker keeps (site: best 2)
RERANK_BATCH = 10      # chunks per reranker prompt (LLMRerank choice_batch_size on the site)

TOKEN_CHARS = 4                # rough characters per token, used only for estimates until the live run records usage
COST_CAP_INR = Decimal("1")    # the per-question cap from DESIGN section 2
