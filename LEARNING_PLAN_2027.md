# Learning plan: 14 Dec 2026 → 1 Mar 2027 (any agent: read this first)

**Goal on 1 Mar 2027:** interview-ready for Senior Python + FastAPI + GenAI roles at Indian service companies. That means: solve easy/medium DSA by hand, write Python and FastAPI/async code without help, explain every GenAI concept from first principles, and walk through **an app I planned and wrote myself**, including the problems I hit.

## Why this plan (EPAM AI Solution Engineer interview, 12 Dec 2026: not selected)
What went well: I explained what I knew calmly, with no blackout or interview fear.
What the interview showed (my own retro, 13 Dec):
1. **Python hands-on is thin.** Reading code Claude wrote helped me understand, but planning and writing it myself is what builds the skill. **Basic DSA** is needed too: 2 problems a day is enough.
2. **Python backend exposure** (FastAPI, asyncio, the usual backend work) is a bottleneck.
3. **Biggest gap: I haven't built an app hands-on recently,** so I've forgotten the real difficulties of building one. Claude's help is fine, but planning and writing the code myself matters most in interviews, especially for Indian service-company roles.
4. **Re-learn every GenAI concept from scratch.**

## How Indian service companies interview for GenAI roles (researched 14 Dec 2026; candidate reports, not official)
- **Cognizant:** RAG built **in plain Python, no libraries**; RAG vs agentic AI using your own resume project. ([InterviewQuery](https://www.interviewquery.com/guides/cognizant-technology-solutions-ai-engineer))
- **Infosys:** two 1-hour technical rounds: LLMs, RAG pipelines, agent frameworks, Python basics; RAG vs fine-tuning, chunking, hallucinations. ([InterviewQuery](https://www.interviewquery.com/guides/infosys-ai-engineer))
- **TCS:** custom RAG design, agent state management, **Python concurrency**, **OOP backend design**. ([Dataford](https://dataford.io/interview-guides/tata-consultancy-services/ai-engineer))
- **Deloitte India:** walk-in, group discussion, then 35 min technical: what RAG is, how agents communicate, fixing poor retrieval, access control in RAG. ([Medium](https://medium.com/@code4545454545/deloitte-india-interview-experience-generative-ai-agentic-ai-developer-consultant-role-826695f0043e))
- **EPAM (my own, 12 Dec):** many short concept questions, pen-and-paper Python, deep dive on my projects.
- **Pattern:** breadth of short concept answers + **plain Python written by me** (OOP, concurrency, RAG without a framework) + a deep dive on my own project.

## Scaler pipeline for DSA and Python / FastAPI (learner decision, 14 Dec 2026)
For **DSA** and **Python / FastAPI**, I follow **Scaler's own module order and problem lists**, solving in **Scaler's editor**. I **don't watch the videos**. For each topic:
1. **I share my Scaler notes** for the topic with the agent (pasted or as a file).
2. **~30 min revision with the agent:** the agent explains the concept from my notes, asks me 3–5 check questions, and I explain it back. The agent fills gaps only from the notes' topic; no new syllabus.
3. **I solve the Scaler problems with no AI help, against a timer** (easy ~15 min, medium ~25–30 min), in Scaler's editor. AI tools stay closed while solving.
4. **After the timer:** I share my solution (or where I got stuck). The agent reviews it (correctness, complexity, edge cases, naming) and gives **hints only**; I retry. A full solution only if I ask after the retry.
5. I log the topic, the problems solved and their times in `LEARNING_TRACKER.md`.

The weekly table below gives the **target topics**; if Scaler's module order differs, follow Scaler's order and note it in the tracker. GenAI concepts and my own app follow the rest of this plan.

## Resources (free unless marked; don't buy another big program, I'm already in Scaler)
| Track | Main resource | Backup / extra |
|---|---|---|
| DSA | **Scaler DSA modules + problem lists, in Scaler's editor** (see the Scaler pipeline above) | Striver's SDE sheet / NeetCode 150 only if Scaler runs out of problems for a topic |
| Python core | **Scaler Python module + problems** (Scaler pipeline), then Python docs + **Fluent Python** (book, paid; read only the chapters for that week) | Corey Schafer (YouTube) for single topics |
| asyncio | **Python Concurrency with asyncio**, Matthew Fowler (book, paid) | Official `asyncio` docs (tasks, `TaskGroup`, `wait_for`) |
| FastAPI | **Scaler Python / FastAPI module + problems** (Scaler pipeline), then the official FastAPI tutorial + Advanced User Guide | DataCamp FastAPI interview questions blog (for mock prep) |
| GenAI foundations | **Karpathy, Neural Networks: Zero to Hero** ("Let's build GPT", "Intro to LLMs") + **3Blue1Brown** transformer videos | Jay Alammar, *The Illustrated Transformer* |
| GenAI engineering | **AI Engineering**, Chip Huyen (book, paid): evals, RAG, agents, LLMOps | Hugging Face LLM course (free) |
| LangGraph / agents | **LangChain Academy: Intro to LangGraph** (free, ~5–6 h, notebooks) | CampusX (Nitish Singh) *Agentic AI using LangGraph* playlist (Hindi, beginner-friendly) |
| RAG / projects | DeepLearning.AI short courses (free to audit; check current pricing) | Krish Naik (YouTube): LangChain / RAG projects |
| Interview Q banks (Sunday mocks) | [amitshekhariitbhu/ai-engineering-interview-questions](https://github.com/amitshekhariitbhu/ai-engineering-interview-questions) | [InterviewBit GenAI questions](https://www.interviewbit.com/varsity/blog/genai-interview-ques-answers/); InterviewQuery company guides |

Rule: a resource is for **understanding**; the skill comes from writing the code myself afterwards without looking.

## Rules for this plan (all agents)
- **I write all the code**: the app, DSA, Python drills **and their tests**. Agents don't write code for these, even "just a scaffold".
- Agent role: explain concepts, ask questions, review my code (point at `file:line`), give a **hint first**, then the specific line only if I'm still stuck. A full solution only if I ask for it **after** I've tried.
- **I plan first:** for every app milestone I write the design / plan myself; the agent critiques it, it doesn't write it.
- Turn off AI inline autocomplete (Copilot etc.) while writing practice code.
- **Struggle log:** every real problem I hit while building goes into `excersices/Self-Build/STRUGGLE_LOG.md` (problem → cause → fix → lesson). These become my interview stories.
- Every Sunday: a 30-min mock on that week's topics (one question at a time, blunt critique), then update the tracker below.
- Keep explanations short and concrete.

## Daily shape (adjust to the hours I actually have)
| Block | Time | What |
|---|---|---|
| DSA | 60–75 min | When a new topic starts: **30 min revision from my Scaler notes** with the agent. Then **2 Scaler problems, timed, no AI**, in Scaler's editor; say the complexity aloud; agent reviews afterwards |
| Concept | 45 min | That week's GenAI or backend concept, from first principles; explain it back in my own words |
| Build | 60–120 min | My own app: plan → write → test → note the struggles |

## Folders
- DSA and Python / FastAPI problems are solved in **Scaler's editor**. Optional: copy a solution I want to keep or have reviewed to `excersices/DSA/weekNN/<problem>.py`.
- `AI-Eng-Interview/python/` — Python interview prep: Module 1 revision page, Neuralascent lesson-fix notes (`NOTES.md`) and PDF. Main Python source is my site, Neuralascent (see `NOTES.md`).
- `excersices/Python-Core/` — Python drills (weeks 1–3).
- `excersices/Self-Build/<app>/` — the app I plan and build from zero (own venv, Docker Compose, tests). `STRUGGLE_LOG.md` next to it.

## The app (I choose and plan it in week 1)
Default suggestion, so the work reinforces my real-project story: **a support-engineering copilot**. FastAPI + PostgreSQL/pgvector, document ingestion and hybrid RAG, a LangGraph agent with tools and human approval, an MCP server, evals, Docker, CI, deployed on Azure Container Apps. I can pick something else, but it must cover backend + RAG + agent + deploy.

## Week by week
| Week | Dates | DSA (2/day) | Python / backend | GenAI concepts | App milestone (I write it) |
|---|---|---|---|---|---|
| 1 | 14–20 Dec | Arrays + hashing (Two Sum, dedupe keeping order, char frequency, first non-repeating, anagram, missing number) | Data model, comprehensions, iterators, generators, `collections` | Tokens and tokenizers, embeddings, cosine similarity | Choose the app; **write my own design doc** (problem, users, functional + non-functional requirements, API list, data model) |
| 2 | 21–27 Dec | Strings + two pointers (palindrome, reverse words, merge sorted, keep first of run) | Functions, decorators, closures, context managers, exceptions (`try/except/else/finally`) | Transformer, self-attention (Q, K, V), positional encoding | Project setup from zero: venv, `pyproject`, ruff, pytest, Docker Compose Postgres; health endpoint + first test |
| 3 | 28 Dec–3 Jan | Sliding window + prefix sums | OOP: classes, ABC + `@abstractmethod`, `@classmethod` / `@staticmethod`, dataclasses, typing; GIL, threads vs processes vs asyncio. **OOP backend design drill (TCS-style):** design the classes for a small service (e.g. a provider-agnostic LLM client with strategy / factory) on paper, then code it | Decoding (temperature, top-p), KV cache, context window, LSTM vs transformer | CRUD with FastAPI + Pydantic v2 + SQLAlchemy 2.0; tests with `TestClient` |
| 4 | 4–10 Jan | Stack + queue (valid parentheses, min stack, next greater) | **asyncio deep:** event loop, `gather`, `wait_for`, `TaskGroup`, semaphores, cancellation, `to_thread` | Prompting, structured output, function / tool calling | Async SQLAlchemy + Alembic migrations; `httpx` client with timeout + retry + backoff |
| 5 | 11–17 Jan | Binary search | FastAPI deep: dependencies, middleware, exception handlers, lifespan, background tasks, settings | RAG basics: chunking, embedding models, vector DB, HNSW. **RAG from scratch in plain Python (Cognizant-style), in `excersices/Python-Core/rag_from_scratch/`:** load a PDF → chunk → embed → store in numpy → cosine top-k → prompt; no LangChain, no vector DB. Also time it on paper once | Auth (JWT access + refresh), per-user data; document upload + ingestion job |
| 6 | 18–24 Jan | Linked lists | Caching (cache-aside, TTL; LRU by hand), rate limiting, logging, SSE streaming | Advanced RAG: BM25 + vector hybrid, RRF, cross-encoder rerank, query rewriting, multi-hop vs cross-doc vs Graph RAG | Chunking + pgvector + hybrid search + rerank in my app |
| 7 | 25–31 Jan | Trees: BFS / DFS | pytest deep: fixtures, mocking, fake LLM, async tests | RAG evaluation: Recall@k, MRR, faithfulness, LLM-as-judge, golden sets | **My own** retrieval eval script with numbers |
| 8 | 1–7 Feb | Heap / top-k + intervals | Concurrency patterns: queues, workers, idempotency, retries | Agents: ReAct, LangGraph state, reducers, checkpointers, `interrupt()`, memory | LangGraph agent with tools + human approval + Postgres checkpointer; streamed answers |
| 9 | 8–14 Feb | Recursion / backtracking basics + graph BFS / DFS | Security: OWASP basics, secrets, input validation, RBAC | Multi-agent, MCP, A2A, guardrails, prompt injection | MCP server for my tools; prompt-injection tests |
| 10 | 15–21 Feb | 1-D DP basics (climbing stairs, house robber, Kadane) | Docker (multi-stage, non-root), K8s basics, CI/CD (GitHub Actions) | LLMOps: tracing, cost, caching, model versioning, CI eval gates; fine-tuning vs RAG, LoRA in one line | Dockerfile + CI pipeline + deploy to Azure Container Apps; tracing; **teardown after** |
| 11 | 22–28 Feb | Mixed timed sets (2 in 45 min) | Review weak spots from the tracker | Platforms in one line each (Foundry, Bedrock / AgentCore, Agent Bricks, Cortex); review all | README, numbers (latency, cost, Recall@k), struggle-log stories; mocks where I explain **my own app** |
| — | **1 Mar** | | | | **Final mock: full loop (DSA + backend + GenAI + my app)** |

**Classical ML (light, weekends from week 4):** precision / recall / F1, overfitting, bagging vs boosting, logistic regression, L1 vs L2, data leakage. One topic per weekend.

## Tracker (update every Sunday)
| Week | DSA done (of 14) | Concepts I can explain without notes | App milestone done? | Sunday mock score | Weak spots |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |
| 5 | | | | | |
| 6 | | | | | |
| 7 | | | | | |
| 8 | | | | | |
| 9 | | | | | |
| 10 | | | | | |
| 11 | | | | | |

## Session log (newest at the bottom)
- **13 Dec 2026 (Claude):** plan created from the learner's EPAM retro. Next: week 1, day 1 (Mon 14 Dec): first 2 DSA problems + choose the app.
- **14 Dec 2026 (Claude):** added Indian service-company interview patterns, the resources table, the week-3 OOP backend design drill and the week-5 plain-Python RAG drill.
- **14 Dec 2026 (Claude):** Scaler pipeline for DSA and Python / FastAPI: my notes → 30 min revision with the agent → timed, no-AI solving in Scaler's editor → agent review with hints. No videos.
