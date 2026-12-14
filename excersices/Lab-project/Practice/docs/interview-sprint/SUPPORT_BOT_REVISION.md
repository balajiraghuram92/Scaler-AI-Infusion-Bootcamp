# Support bot: 5-minute revision sheet

The internal support assistant (stage 1) and the Slack status bot (stage 3), part of the backport project. **Confirmed** = settled with you in the mock sessions. **(open)** = not settled yet: don't claim it in the room, or describe it as "the way to do it is…".

---

## 1. One-minute story (say this)
> "Before backport automation, we built an internal support assistant for the teams that work with enterprise customers. Years of history (old tracker cases, an old Slack snapshot, legacy pull requests) was stuck in search-only dumps after migrations. We embedded it into PostgreSQL with pgvector, one store per source, gated by Entra ID. If someone gives a bug ID, we do an exact lookup; if they describe a symptom, we run hybrid search (full text plus vectors, fused with RRF, then a BGE reranker) and the model answers with citations. In early 2026 we added a Slack bot: someone asks for a ticket's status, and the agent checks Jira live, related Slack threads, pull requests mentioning the ID and our backport dashboard, then replies in the thread."

---

## 2. Who, what, why
| | |
|---|---|
| **Users** | Internal customer-facing teams (per vertical, e.g. gaming). **Not customers.** |
| **What they asked** | "What's the status of bug X?", "Was this fixed before / in which version?", "Has anyone seen this symptom?", "Can this backport be sped up for version Y?" |
| **Why it was needed** | Tracker, VCS and chat migrations (2022–23) left history in dumps: search only, no API, dead links |
| **Where actions were recorded** | FogBugz (old) / Jira (new); the bot answered, humans recorded decisions |

---

## 3. How it worked (stage 1, 2023–24)

```
user question
   │
   ├─ contains a bug ID?  ── yes ─► exact PostgreSQL lookup (WHERE case_id = …)  ─┐
   │                                                                              │
   └─ no (symptom text) ─► hybrid search per source store                         │
                            ts_rank full text  +  pgvector cosine (HNSW)          │
                            → RRF  Σ 1/(60+rank)  → top 30                         │
                            → BGE cross-encoder reranker → top 5                  │
                                                                                  ▼
                         metadata filters (platform, version, module)  →  LLM answers
                         with citations (ticket IDs, links)  →  user
```

- **Sources (one store each):** FogBugz cases, the old Slack snapshot, legacy Mercurial PRs. Later Jira, Zendesk.
- **Chunking:** one chunk per record (ticket description, comment, Slack thread, PR description). Long records split ~850 tokens (FogBugz) / ~1,250 (Jira), 120–150 overlap, tuned on Recall@5. Code not embedded.
- **Isolation:** separate stores + Entra ID. *"A filter bug can't leak data that isn't in the same database."*
- **Platform:** reused the internal AI platform team's assistant code and plumbing, with **separate enterprise data stores** (enterprise data couldn't be visible to the whole office).
- **Model:** Azure OpenAI via Foundry (GPT-3.5 Turbo + ada-002 in early R&D → GPT-4-class later).
- **Retrieved text** goes into a delimited context block, not the system prompt (prompt-injection safety).
- **(open)** The user interface: a chat window or a search page? A fixed chain (retrieve → answer) or a ReAct agent with tools?

## 4. Stage 2: reuse
The backport automation reused the same retrieval (find the original fix, related regressions, rename history).

## 5. Stage 3: the Slack bot (early 2026)
- Runs as an **A2A agent on Container Apps**.
- A user asks in Slack: *"status of case 12345?"*
- The agent checks, through **MCP tools**:
  1. **Jira** live (own REST tools: JQL text search + key lookup; later Atlassian's official MCP server, GA ~Feb 2026)
  2. **Related Slack threads** (vector history + live Slack search; Slack's MCP server GA 17 Feb 2026)
  3. **Git PRs** mentioning the ID
  4. **Backport dashboard** status (running / done / failed)
- Replies in the thread with a summary and links.
- **ReAct-style** here: the model decides which tools to call (the backport flow itself is a fixed graph).

## 6. Freshness: the war story
> "We tried embedding every new Jira and Slack event through a queue, but under load it lagged and most of it was chatter, so we went back to embedding the IT team's bi-weekly exports. For anything newer, the agent searched Jira and Slack live by bug ID or client name. Vectors for history, live keyword search for what's new."
- Incremental re-embed: key = channel + thread timestamp, **content hash**, upsert (only changed items re-embedded).
- **Vectors matter most on Slack:** people describe symptoms and rarely quote a bug ID.

## 7. How it was evaluated (say it carefully)
- Retrieval: golden set of real questions with expected tickets → Recall@5, Precision@k, MRR, nDCG + RAGAS (faithfulness, answer relevancy, context precision, context recall), judge GPT-4.1. *(Confirmed for the backport RAG side; for the chatbot itself it's **(open)**.)*
- **Don't say** "another team member handled the Slack bot eval": you owned all the AI work. If unsure: *"The same golden-set approach: real questions, expected tickets, Recall@5 and faithfulness."*

## 8. Likely follow-ups, short answers
| Question | Answer |
|---|---|
| Why not just use Jira search? | History lived in the old dumps, not Jira; and symptoms don't match keywords |
| Why separate stores per source? | Different shapes and chunk sizes, and the access boundary |
| How do you stop hallucinated status? | Status comes from tools (Jira, dashboard), never from the model's memory; cite the source; "I couldn't find it" allowed |
| What if Jira is down? | Timeout + tell the user which source failed; answer from the rest |
| Bot permissions? | Read-only tokens, scoped, in Key Vault; it never writes to Jira |
| Who can see what? | Entra ID groups → only enterprise teams reach the enterprise stores |
| Cost? | Small model for routing / summarising, exact lookup skips search entirely for ID questions |

---

## 9. Questions for Gemini (or any AI) to ask you, to fill the gaps

Paste this to the AI: *"Interview me about my support bot project, one question at a time. After my answer, write down the confirmed fact. Don't invent details. Here are the questions."*

**Users and scope**
1. Who exactly used the stage-1 assistant, and how many people (pilot → full rollout)?
2. Through what interface: a web chat, a search page, Teams, or Slack from the start?
3. What were the top three question types, with one real example of each (no client names)?
4. Did users trust it from day one? What made them trust it?

**Architecture**
5. Was stage 1 a fixed chain (retrieve → answer) or an agent that chose tools? Why?
6. How did the bot know a message contained a bug ID: regex, the LLM, or both? What formats did IDs have?
7. How did answers show sources: links, ticket IDs, quoted snippets?
8. Did it keep conversation memory (follow-up questions)? Short-term only, or long-term preferences too?
9. What did the AI platform team's code give you, and what did you build yourself?
10. Which model did it use at each stage (2023, 2024, 2025–26)? Why did you switch?

**Data**
11. How big were the dumps (number of cases, Slack messages, PRs)?
12. What cleaning did the data need (HTML, signatures, bot messages, duplicates)?
13. How did you map old case IDs to new Jira keys after the migration?
14. How did you handle Slack threads: whole thread as one chunk, or per message?

**Slack bot (stage 3)**
15. How did the Slack bot get invoked: mention, slash command, a dedicated channel?
16. Which tools did it call, in what order, and did it ever call them in parallel?
17. How long did a typical answer take, and what was the slowest part?
18. What happened when a source was down or returned nothing?
19. Did it ever take an action (create a ticket, request a backport speed-up), or only read?

**Quality and failure**
20. What was the worst wrong answer it gave, and what did you change afterwards?
21. How did you measure quality: a golden set, thumbs up/down, user complaints? Any number?
22. How did you stop it from stating an outdated status?
23. Did anyone try to get data they shouldn't see? How was it blocked?

**Outcome**
24. What changed for users: time saved per question, fewer pings to engineers, faster escalations?
25. What would you do differently if you rebuilt it today (e.g. Foundry IQ, official MCP servers, better evals)?

When the answers come back, update `BACKPORT_FINAL.md` §5a and this sheet, and remove the **(open)** marks you've settled.
