import type { BotApi, ChatEvent, DemoUser } from "./types";

// All calls go to the same origin under /api.
// Dev: Vite proxies /api to FastAPI. Docker/Azure: nginx proxies /api to the api container.
const BASE = "/api";

function parseSseBlock(block: string): ChatEvent | null {
  const dataLines: string[] = [];
  for (const line of block.split("\n")) {
    if (line.startsWith(":")) continue; // SSE comment / keep-alive
    if (line.startsWith("data:")) dataLines.push(line.slice(5).trimStart());
  }
  if (dataLines.length === 0) return null;
  const data = dataLines.join("\n");
  try {
    return JSON.parse(data) as ChatEvent;
  } catch {
    return { type: "error", message: `Could not parse event: ${data.slice(0, 200)}` };
  }
}

async function* postStream(
  path: string,
  body: unknown,
  userId: string,
  signal: AbortSignal,
): AsyncGenerator<ChatEvent> {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
      "X-User-Id": userId,
    },
    body: JSON.stringify(body),
    signal,
  });

  if (!res.ok || !res.body) {
    const text = await res.text().catch(() => "");
    throw new Error(`HTTP ${res.status}: ${text || res.statusText}`);
  }

  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer = (buffer + value).replace(/\r\n/g, "\n");
    let sep: number;
    while ((sep = buffer.indexOf("\n\n")) !== -1) {
      const event = parseSseBlock(buffer.slice(0, sep));
      buffer = buffer.slice(sep + 2);
      if (event) yield event;
    }
  }
  const tail = parseSseBlock(buffer.trim());
  if (tail) yield tail;
}

export const httpApi: BotApi = {
  async listUsers(): Promise<DemoUser[]> {
    const res = await fetch(`${BASE}/users`);
    if (!res.ok) throw new Error(`HTTP ${res.status} loading users`);
    return (await res.json()) as DemoUser[];
  },

  chat(req, signal) {
    return postStream(
      `/bots/${encodeURIComponent(req.botId)}/chat`,
      { thread_id: req.threadId, message: req.message },
      req.userId,
      signal,
    );
  },

  resume(req, signal) {
    return postStream(
      `/bots/${encodeURIComponent(req.botId)}/resume`,
      { thread_id: req.threadId, interrupt_id: req.interruptId, resume: req.resume },
      req.userId,
      signal,
    );
  },
};
