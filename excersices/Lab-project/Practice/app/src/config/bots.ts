// The list of help bots shown in the dropdown.
// To add a bot: add an entry here, and add a matching router in the FastAPI app
// at /api/bots/<id>/chat and /api/bots/<id>/resume.

export interface BotConfig {
  /** URL slug and API path segment: /bots/<id> in the UI, /api/bots/<id>/... on the backend. */
  id: string;
  name: string;
  tagline: string;
  description: string;
  status: "ready" | "coming-soon";
  placeholder: string;
  /** Example prompts shown on an empty chat. */
  suggestions: string[];
  /** What the backend actually does today vs. what is planned. Shown read-only in the config panel. */
  capabilities?: Capability[];
  /** Opt-in admin actions. Set only for bots that serve POST /api/bots/<id>/admin/ingest (RAG bots). */
  adminOps?: { supportsIngest: boolean };
}

export interface Capability {
  name: string;
  detail: string;
  status: "live" | "planned";
}

export const BOTS: BotConfig[] = [
  {
    id: "assistant",
    name: "Super App Assistant",
    tagline: "Routes every request to the right specialist bot",
    description:
      "LangGraph supervisor that classifies intent with structured output, routes via Command(goto=...) to specialist subgraphs, asks to clarify on low confidence, and preserves HITL approvals.",
    status: "ready",
    placeholder: "Ask about trips, NPS, store policies, or investments…",
    suggestions: [
      "Plan a 3-day budget trip to Goa and book the cheapest stay.",
      "Why did NPS drop this quarter?",
      "What is the store return policy window?",
      "Evaluate LDG at 2.5% for the investment committee.",
    ],
    capabilities: [
      { name: "Structured intent router", detail: "Pydantic IntentDecision + Command(goto=...)", status: "live" },
      { name: "Specialist subgraphs", detail: "Trip Buddy, NPS Analyst, Doc RAG, Agentic RAG, Committee", status: "live" },
      { name: "Clarify on low confidence", detail: "Threshold gate avoids misrouting ambiguous queries", status: "live" },
      { name: "Per-user Postgres memory", detail: "Isolated ('assistant', user_id) store namespace", status: "live" },
    ],
  },
  {
    id: "doc-rag",
    name: "Doc RAG",
    tagline: "Hybrid pgvector + full-text RAG with citations & cost tracking",
    description:
      "Chunks and PII-redacts policy documents, fuses pgvector cosine + Postgres TSVECTOR via RRF, reranks candidates, strips prompt injections, and refuses without valid citations.",
    status: "ready",
    placeholder: "Ask about returns, shipping, or warranties…",
    adminOps: { supportsIngest: true },
    suggestions: [
      "How many days do I have to return an item?",
      "How long does standard shipping take?",
      "What does the warranty cover?",
    ],
    capabilities: [
      { name: "Hybrid retrieval + RRF", detail: "pgvector cosine + Postgres TSVECTOR fused via RRF", status: "live" },
      { name: "PII & injection guard", detail: "Luhn/Verhoeff redaction + quarantined chunks", status: "live" },
      { name: "LLM reranker + fail-closed", detail: "Rerank fallback & no-citation refusal", status: "live" },
      { name: "Tenant isolation & cost", detail: "Scoped by user_id + Decimal token cost", status: "live" },
    ],
  },
  {
    id: "agentic-rag",
    name: "Agentic RAG",
    tagline: "Adaptive retrieve → grade → rewrite loop (reuses Doc RAG)",
    description:
      "Grades retrieved passages for relevance, rewrites queries up to 2 retries when evidence is weak, and falls back cleanly instead of hallucinating.",
    status: "ready",
    placeholder: "Ask a multi-step policy question…",
    suggestions: [
      "Can I return a waterproof jacket after washing it?",
      "Do community tips override the standard return policy?",
    ],
    capabilities: [
      { name: "Shared Doc RAG retriever", detail: "Reuses pgvector + TSVECTOR RRF ranker", status: "live" },
      { name: "Relevance grading", detail: "Filters noisy passages before synthesis", status: "live" },
      { name: "Bounded query rewrite", detail: "Max 2 retries before not-enough-evidence fallback", status: "live" },
    ],
  },
  {
    id: "investment-committee",
    name: "Investment Committee",
    tagline: "Parallel analyst seats, debate, judge & HITL approval",
    description:
      "Runs parallel Technical, Fundamental & Risk seats, 2-round Bull/Bear debate, deterministic Decimal risk gates, Devil's Advocate judge, and HITL approval bound to payload_hash.",
    status: "ready",
    placeholder: "Evaluate LDG at 2.5%…",
    suggestions: [
      "Evaluate LDG at 2.5%",
      "Should we buy NGP for 2%?",
      "Assess KTX at 2%",
    ],
    capabilities: [
      { name: "Parallel seat fan-out", detail: "Technical, Fundamental & Risk seats + state reducer", status: "live" },
      { name: "Cited Bull/Bear debate", detail: "Max 2 rounds with fact_id checks", status: "live" },
      { name: "Risk & confidence gates", detail: "Decimal limits + confidence floor + Devil's Advocate", status: "live" },
      { name: "HITL & Postgres audit", detail: "interrupt() payload_hash + committee_decisions table", status: "live" },
    ],
  },
  {
    id: "claimsense",
    name: "ClaimSense",
    tagline: "PII-redacted insurance claims with fraud checks & HITL review",
    description:
      "Redacts PII and strips prompt injections before any LLM call, verifies coverage clauses, computes payable amounts in Decimal, flags fraud, and pauses for reviewer approval.",
    status: "ready",
    placeholder: "Assess motor claim on MP-1001 for ₹25000…",
    suggestions: [
      "Assess collision claim on MP-1001 for ₹25000",
      "Check MP-1002 claim for ₹120000",
    ],
    capabilities: [
      { name: "Pre-LLM PII redaction", detail: "Masks email, phone, PAN, Aadhaar, card & plates", status: "live" },
      { name: "Deterministic Decimal math", detail: "Depreciation, deductible, co-pay & sum insured cap", status: "live" },
      { name: "Fraud & injection checks", detail: "New policy, high multiple, duplicate & injection flags", status: "live" },
      { name: "RBAC via get_current_user", detail: "Roles from DB identity only; headers ignored", status: "live" },
    ],
  },
  {
    id: "trip-buddy",
    name: "Trip Buddy",
    tagline: "Plan and book group trips",
    description:
      "Plans trips from your preferences and past trips, checks weather and stays, and books only after you approve.",
    status: "ready",
    placeholder: "Where do you want to go?",
    adminOps: { supportsIngest: true },
    suggestions: [
      "Plan a 3-day budget trip to Goa for me, and book the cheapest stay.",
      "Somewhere in the hills for a long weekend in January?",
      "What did I like about my last trip?",
    ],
    capabilities: [
      { name: "Preference onboarding", detail: "LangGraph interrupt, saved to users.prefs", status: "live" },
      { name: "Episodic memory", detail: "pgvector, filtered by user_id", status: "live" },
      { name: "Hybrid retrieval", detail: "pgvector + Postgres FTS, RRF", status: "live" },
      { name: "Human approval gate", detail: "Booking runs only after Approve", status: "live" },
      { name: "Durable checkpoints", detail: "AsyncPostgresSaver (Phase 2)", status: "live" },
      { name: "Weather + tool calling", detail: "Open-Meteo, bind_tools (Phase 3)", status: "live" },
      { name: "MCP tool server", detail: "FastMCP (Phase 4)", status: "live" },
      { name: "A2A booking agent", detail: "Separate service (Phase 5)", status: "live" },
    ],
  },
  {
    id: "nps-analyst",
    name: "NPS Analyst",
    tagline: "Multi-agent bank NPS & revenue-at-risk analyst",
    description:
      "Runs three parallel analysts over bank survey CSVs, computes revenue at risk in Decimal, fact-checks every headline figure, and queues RM callbacks only after your approval.",
    status: "ready",
    placeholder: "Why did NPS drop this quarter?",
    suggestions: [
      "Why did NPS drop this quarter?",
      "Which product has the highest revenue at risk?",
      "What fixes recover the most NPS points first?",
    ],
    capabilities: [
      { name: "Parallel fan-out/fan-in", detail: "Score, VoC & Churn analysts run in parallel", status: "live" },
      { name: "Deterministic money maths", detail: "pandas + Decimal; LLM writes words only", status: "live" },
      { name: "Label-aware fact check", detail: "Bounded 2-attempt rewrite on number/sign mismatch", status: "live" },
      { name: "HITL settings & approval", detail: "Scenario card + HMAC payload_hash callback gate", status: "live" },
    ],
  },
  {
    id: "ai-tutor",
    name: "AI Tutor",
    tagline: "Answers from course material, with citations",
    description: "Agentic RAG tutor (capstone P21). Not built yet.",
    status: "coming-soon",
    placeholder: "Ask about the course…",
    suggestions: [],
  },
  {
    id: "vendor-risk",
    name: "Vendor Risk Assessor",
    tagline: "Reviews vendor AI tools, with a human approval gate",
    description: "Capstone P7. Not built yet.",
    status: "coming-soon",
    placeholder: "Which vendor should I assess?",
    suggestions: [],
  },
];

export function findBot(id: string | undefined): BotConfig | undefined {
  return BOTS.find((b) => b.id === id);
}
