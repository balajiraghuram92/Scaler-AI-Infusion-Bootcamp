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
    suggestions: [
      "Plan a 3-day budget trip to Goa for me, and book the cheapest stay.",
      "Somewhere in the hills for a long weekend in January?",
      "What did I like about my last trip?",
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
