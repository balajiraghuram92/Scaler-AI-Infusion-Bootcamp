"""Tunable limits. Every agentic loop reads its cap from here, so the tests can assert the cap."""

ABSTAIN_TOKEN = "INSUFFICIENT_EVIDENCE"  # the model replies with this when the context cannot answer

CHUNK_MAX_CHARS = 500  # soft cap per chunk; paragraphs are packed up to this size
RETRIEVAL_K = 4        # chunks returned by one search
CANDIDATE_POOL = 10    # candidates taken from each signal (BM25, vector) before fusion
RRF_K = 60             # reciprocal rank fusion damping constant

MAX_QUERIES = 3        # pattern 3 rewrites and pattern 8 plan steps
MAX_HOPS = 3           # pattern 4 sub-questions
MAX_ATTEMPTS = 3       # pattern 5: first try plus two retries
MIN_RELEVANT = 1       # pattern 6: fewer relevant chunks than this counts as weak retrieval
WEB_K = 3              # pattern 6: web results per fallback
MAX_REVISIONS = 1      # pattern 8: writer revisions after a failed check
