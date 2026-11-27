"""Single source of truth for the docs tutor (site scope): sources, paths and limits.

Adding a documentation source means one entry in SOURCES, then re-running the pipeline.
No UI or API code holds a source list. Values come from the site page
(AWS-Capstone/ai-tutor-problem, sections 4 to 6) unless a comment says otherwise.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # the code/ folder
DATA_DIR = ROOT / "data"                       # gitignored: pipeline output lives here
DOCS_DIR = DATA_DIR / "docs"                   # step 1: markdown per source
DOCUMENTS_FILE = DATA_DIR / "documents.jsonl"  # step 2: one cleaned page per line
CHUNKS_FILE = DATA_DIR / "chunks.jsonl"        # step 2: heading-aware chunks
KB_DIR = DATA_DIR / "kb"                       # step 3: raw/, generated/, wiki/

EMBED_DIM = 768          # Azure embedding deployment, fixed in the pgvector column
CHAT_MAX_TOKENS = 1024   # answer length cap for the agent model

SOURCES = {
    "peft": {
        "label": "PEFT (LoRA & adapters)",
        "repo": "https://github.com/huggingface/peft.git",
        "docs_path": "docs/source",
        "url_base": "https://huggingface.co/docs/peft/",
        "exclude": [],
    },
    "trl": {
        "label": "TRL (SFT, DPO, GRPO)",
        "repo": "https://github.com/huggingface/trl.git",
        "docs_path": "docs/source",
        "url_base": "https://huggingface.co/docs/trl/",
        "exclude": [],
    },
    "openai_agents": {
        "label": "OpenAI Agents SDK",
        "repo": "https://github.com/openai/openai-agents-python.git",
        "docs_path": "docs",
        "url_base": "https://openai.github.io/openai-agents-python/",
        # Translations, generated API stubs and build scripts are not taught.
        "exclude": ["ja/", "ko/", "zh/", "ref/", "scripts/"],
    },
}

# Topic pages in the wiki: a page is listed when its title or text contains a keyword.
TOPICS = {
    "lora-adapters": ["lora", "adapter"],
    "sft-and-dpo": ["sft", "dpo"],
    "agent-handoffs": ["handoff"],
    "guardrails": ["guardrail"],
}

# Chunking (pipeline step 2). Token counts are len(text) // 4 + 1, good enough for budgets.
CHUNK_TOKENS = 600

# Retrieval (search/)
DENSE_TOP_K = 15              # candidates from vector search
BM25_TOP_K = 15               # candidates from keyword search
RRF_K = 60                    # Reciprocal Rank Fusion constant
FINAL_TOP_K = 6               # passages returned per tool call
CONTEXT_TOKEN_BUDGET = 4000   # passage tokens per tool call

# Knowledge-base shell (kbshell/)
KB_COMMAND_LIMIT = 8          # run_kb_command calls per question
KB_COMMAND_TIMEOUT = 8        # seconds per command
KB_MAX_OUTPUT_CHARS = 12_000  # output cap per command

# API (site_api.py)
MAX_MESSAGE_CHARS = 2000
