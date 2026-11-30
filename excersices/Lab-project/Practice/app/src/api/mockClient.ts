// Fake backend so the UI can be tried before FastAPI exists.
// It follows the same event contract as the real API, with canned Trip Buddy replies.
// Nothing here is real data.

import type { BotApi, ChatEvent, DemoUser, IngestResult, Interrupt, ResumeValue } from "./types";

const USERS: (DemoUser & { hasPrefs: boolean })[] = [
  { user_id: "11111111-1111-4111-8111-111111111111", display_name: "Asha (has preferences)", hasPrefs: true },
  { user_id: "22222222-2222-4222-8222-222222222222", display_name: "Ravi (has preferences)", hasPrefs: true },
  { user_id: "33333333-3333-4333-8333-333333333333", display_name: "New user (no preferences)", hasPrefs: false },
];

interface ThreadState {
  onboarded: boolean;
  cheaper: boolean;
}
const threads = new Map<string, ThreadState>();

function sleep(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) return reject(new DOMException("Aborted", "AbortError"));
    const t = setTimeout(resolve, ms);
    signal.addEventListener(
      "abort",
      () => {
        clearTimeout(t);
        reject(new DOMException("Aborted", "AbortError"));
      },
      { once: true },
    );
  });
}

async function* say(text: string, signal: AbortSignal): AsyncGenerator<ChatEvent> {
  for (const word of text.split(/(\s+)/)) {
    await sleep(25, signal);
    yield { type: "token", text: word };
  }
}

async function* tool(name: string, detail: string, signal: AbortSignal): AsyncGenerator<ChatEvent> {
  yield { type: "tool", name, status: "start", detail };
  await sleep(450, signal);
  yield { type: "tool", name, status: "end" };
}

function planInterrupt(cheaper: boolean): Interrupt {
  const stay = cheaper ? "Palm Grove Homestay" : "Sea Breeze Guesthouse";
  const perNight = cheaper ? 1800 : 3000;
  const nights = 2;
  const people = 2;
  const travel = 2400;
  const food = 1500;
  const stayTotal = perNight * nights;
  const perPerson = Math.round(stayTotal / people + travel + food);
  return {
    id: `int-${Date.now()}`,
    kind: "approval",
    title: "Book this trip?",
    summary: `3 days in Goa, quiet South Goa beaches. Weather: mostly sunny, 31°C.`,
    details: [
      { label: "Destination", value: "Goa (South)" },
      { label: "Dates", value: "12–14 Dec" },
      { label: "Stay", value: `${stay}, ₹${perNight}/night × ${nights} nights` },
      { label: "Travel (per person)", value: `₹${travel}` },
      { label: "Food (per person)", value: `₹${food}` },
    ],
    total: `₹${perPerson.toLocaleString("en-IN")} per person (${people} people sharing)`,
    payload: { place_id: "GOA", stay, nights, people },
  };
}

async function* planFlow(state: ThreadState, signal: AbortSignal): AsyncGenerator<ChatEvent> {
  // On "cheaper" feedback only the stays change; weather and tips are reused from state.
  if (!state.cheaper) yield* tool("get_weather", "Goa, 12–14 Dec", signal);
  yield* tool("search_stays", state.cheaper ? "Goa, under ₹2,000/night" : "Goa, budget", signal);
  if (!state.cheaper) yield* tool("search_travel_tips", "Goa December", signal);
  yield* say(
    state.cheaper
      ? "I found a cheaper stay a little further from the beach. December is peak season, so prices are higher than in the monsoon, but the weather is dry. Here is the updated plan:"
      : "December is a good time for Goa: dry and sunny. Since you prefer quiet places, I picked South Goa over Baga. Here is the plan:",
    signal,
  );
  yield { type: "interrupt", interrupt: planInterrupt(state.cheaper) };
  yield { type: "done" };
}

function threadState(threadId: string): ThreadState {
  let s = threads.get(threadId);
  if (!s) {
    s = { onboarded: false, cheaper: false };
    threads.set(threadId, s);
  }
  return s;
}

export const mockApi: BotApi = {
  async listUsers() {
    return USERS.map(({ user_id, display_name }) => ({ user_id, display_name }));
  },

  async triggerIngest(_botId: string, _adminKey: string): Promise<IngestResult> {
    await new Promise((resolve) => setTimeout(resolve, 400));
    return { status: "ok", embedded: 5, batches: 1 };
  },

  async *chat(req, signal) {
    if (req.botId !== "trip-buddy") {
      yield* say(`(Mock) There is no backend for "${req.botId}" yet.`, signal);
      yield { type: "done" };
      return;
    }
    const state = threadState(req.threadId);
    const user = USERS.find((u) => u.user_id === req.userId);
    yield* tool("load_memory", "preferences + past trips", signal);

    if (user && !user.hasPrefs && !state.onboarded) {
      yield* say("Before I plan, a couple of quick questions so the plan fits you.", signal);
      yield {
        type: "interrupt",
        interrupt: {
          id: `int-${Date.now()}`,
          kind: "input",
          title: "Your travel preferences",
          prompt: "Only what I couldn't tell from your message. You can skip and I'll use defaults.",
          fields: [
            { name: "food", label: "Food", type: "select", options: ["No preference", "Vegetarian", "Vegan", "Non-vegetarian"] },
            { name: "pace", label: "Pace", type: "select", options: ["Relaxed", "Balanced", "Packed"] },
            { name: "avoid", label: "Anything to avoid?", type: "text", placeholder: "e.g. crowded beaches, long drives" },
          ],
          allow_skip: true,
        },
      };
      yield { type: "done" };
      return;
    }
    yield* planFlow(state, signal);
  },

  async *resume(req, signal) {
    const state = threadState(req.threadId);
    const r: ResumeValue = req.resume;
    switch (r.action) {
      case "submit":
        state.onboarded = true;
        yield* tool("save_preferences", "source = user", signal);
        yield* say("Thanks, saved. I won't ask again.", signal);
        yield* planFlow(state, signal);
        return;
      case "skip":
        state.onboarded = true;
        yield* tool("save_preferences", "source = default", signal);
        yield* say("No problem, I'll use default preferences.", signal);
        yield* planFlow(state, signal);
        return;
      case "reject":
        state.cheaper = true;
        yield* say(`Got it: "${r.feedback || "something different"}". Re-checking stays only; weather is unchanged.`, signal);
        yield* planFlow(state, signal);
        return;
      case "approve":
        yield* tool("booking_agent (A2A)", "book approved payload", signal);
        yield* tool("save_memory", "trip to Goa, Dec", signal);
        yield* say(
          `Booked! Confirmation TB-${Math.floor(1000 + Math.random() * 9000)} (mock). I've saved this trip to your memory for next time.`,
          signal,
        );
        yield { type: "done" };
        return;
    }
  },
};
