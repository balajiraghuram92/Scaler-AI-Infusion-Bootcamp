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
