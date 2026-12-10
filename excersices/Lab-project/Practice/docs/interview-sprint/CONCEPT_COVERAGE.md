# JD concept coverage: issue_intel + localizer (9 Dec 2026)

Goal: by **Fri 11 Dec morning**, both projects are understood end to end, and each JD concept has a place in one of them. While filling in a project, we are also covering the concept.

**Order:** finish **issue_intel** (foundation ✓, then AI: adapter → agents + supervisor → RAG → eval → router), then **localizer** (foundation cards already on the page, then AI: judge, calibration run, review graph, store, router).

Status: ✓ walked through · ◐ built by an agent but not yet walked through or reviewed · ✗ gap (fix with a small Gemini add, or prepare as a talking point).

## 1. Coverage matrix

| JD concept | issue_intel | localizer | Status | Action |
|---|---|---|---|---|
| **Python depth** (typing, dataclass vs Pydantic, Protocol, Callable DI, regex, AST, subprocess) | ast_map, backport, gitops | syntax, masking, validators, batching | ✓ | Coding drills separately |
| **Agentic: tool calling** | agents.py (triage uses Jira/Slack tools) | — | ◐ | Card: CA3 |
| **Multi-agent orchestration / supervisor** | supervisor_graph.py (supervisor → triage → fix → backport subgraph → review) | — | ◐ | Card: CA3 (routing PATCH-POINT CA3-a) |
| **LangGraph** (StateGraph, Command routing, subgraph, interrupt, checkpointer) | graph.py ✓, supervisor_graph.py | graph.py (review interrupt) | ◐ | Cards: CA3, CA2 |
| **MCP** | mcp_servers ✓ (scope finding) | — | ✓ | Fix the `allowed_scopes` gap in the story |
| **Memory** (short-term checkpoints, long-term store) | checkpointer only | store.py (Postgres ItemResult repository) | ◐ / ✗ long-term | Talking point: `PostgresStore` for reviewer preferences and past decisions |
| **Human in the loop** | interrupt approval ✓, writeback approval tokens | review interrupt | ◐ | Cards: CA4-c, CA2 |
| **Guardrails / bounded agents** | adapter AST guards (CA1-a/b), fix-agent path + test-weakening guard, max 3 attempts (CA3-b/c) | validator hard gate, cap at 2 ✓ | ◐ | Cards: CA1, CA3 |
| **Structured output** | AdaptDecision, TriageResult, FixProposal (Pydantic) | ScanResult, judge output | ◐ | Cards |
| **Advanced RAG** (hybrid tsvector + pgvector, RRF, LLM rerank with fallback, lineage expansion, citations) | rag/retriever, store, synthesizer | — | ◐ | Card: CA4 (RRF k = CA4-a) |
| **RAG security** (scope ACLs, per-scope synthesis, injection sanitising, leakage = 0) | rag/synthesizer (CA4-b), retriever filters | — | ◐ | Card: CA4 |
| **Chunking / embeddings choice** | rag/store (embeddings via `core/llminfo`) | — | ◐ / ✗ chunking | Talking point: chunk by record (ticket, commit, thread), not by fixed tokens; say why |
| **AI evaluation** | eval/retrieval_eval (Recall@5, MRR, citation validity, leakage), seeded_bugs (8 scenarios), run_eval exit 0/1/2/3 | calibration.py ✓ (kappa), calibration_run, judge | ◐ | Cards: CA5, CA2 |
| **LLM-as-judge + calibration** | — | judge.py, calibration_run.py | ◐ | Card: CA2 |
| **Observability / AgentOps** (stage traces, tokens, cost, latency) | supervisor StageRecord + `_cost_usd`, `core/observability.py` | — | ◐ | Card: CA3 (tracing) |
| **CI/CD + eval release gate** | run_eval exit codes | — | ✗ not in CI | Gemini add: an issue_intel job in `.github/workflows/eval-gate.yml` (the super app already has a gate) |
| **API integration / FastAPI / async** | router.py (async SSE via core.bot_router) | router.py | ◐ | Card: CA6 |
| **Docker / K8s** | `api/Dockerfile` (shared) | same | ◐ | Talking point: multi-stage image, health probes, HPA on queue depth for batch workers |
| **Cloud (Azure Foundry, AWS Bedrock/ECS/EKS)** | — | Azure Translator, Global Batch | ✗ | Talking point: the AWS ↔ Azure map (Fri AM block) |
| **Security / RBAC / governance / Responsible AI** | approval tokens, scope ACLs, bot-comment loop guard, test-weakening guard | CSV formula-injection guard, golden data never used for training | ◐ | Collect into one "governance" answer |
| **Cost and performance** | cost per run in StageRecord | batch = score only, cheap; chunking 10k–50k words | ◐ | Quote: cost per run, cost per 10k words |
| **Classical ML fundamentals** | — | — | ✗ | Option A (Gemini add, ~1 chunk): TF-IDF + LogisticRegression **component-triage baseline** next to the LLM triage agent, with precision/recall/F1 and a confusion matrix. Option B: talking points from your CV / segmentation background |
| **Data-focused project** (preferred in JD) | Rename-lineage table (mined, labelled, dashboarded) | Golden set, linguist labels | ✓ story | Use the lineage mining + human labelling as the "data project" |
| **Fine-tuning** | — | — | ✗ | Talking point only: when not to fine-tune (RAG + prompt first), LoRA basics |
| **AI SDLC tools** (Claude Code, Codex, Copilot) | Real project: agents on EC2 mining history | — | ✓ story | Use the AGENTS.md workflow + the EC2 mining story |
| **Stakeholder management** | HITL "don't backport" decisions, stability guard | Vendor / client returns with reason | ✗ stories | Prepare 2 stories (a disagreement; a scope/priority trade-off) |

## 2. Plan to Friday morning

| When | Block |
|---|---|
| Wed night (9 Dec) | issue_intel AI cards: **CA1 adapter** + **CA3 agents/supervisor** (tool calling, multi-agent, guards, tracing) |
| Thu AM | issue_intel: **CA4 RAG** + **CA5 eval** + **CA6 router**; review PATCH-POINTs (II1-a/b/c, CA1-a/b, CA3-a/b/c, CA4-a/b/c, CA5-a/b). Recall questions on issue_intel |
| Thu PM | localizer: foundation cards (already on the page) + **CA2 judge / calibration run / review graph** + CA6 store/router. Recall questions on localizer |
| Thu night | Gemini adds (optional, if time): issue_intel eval job in CI; TF-IDF + LogReg triage baseline. Agent reviews the diffs |
| Fri AM | Fill the ✗ talking points (cloud map, Docker/K8s, fine-tuning, chunking, long-term memory) + stakeholder stories → move to AI Eng interview questions |

Gemini prompts for the gaps and fixes: [GEMINI_FINISH_PROMPTS.md](GEMINI_FINISH_PROMPTS.md) (G1–G7 now, G8 after the interview).

## 3. Open PATCH-POINTs (learner)
issue_intel: II1-a (branch rule), II1-b (threshold 0.6), II1-c (adapter seam), CA1-a (adapter guard list), CA1-b (decline rule), CA3-a (supervisor routing), CA3-b (attempt cap), CA3-c (test-weakening guard), CA4-a (RRF k), CA4-b (per-scope synthesis), CA4-c (approval token check), CA5-a (metric definitions), CA5-b (release thresholds).
localizer: LZ1-a (mask parity), LZ1-b (cap at 2), LZ2-a / CA2-a (judge rubric), LZ2-b (kappa), CA2-b (kappa threshold).
