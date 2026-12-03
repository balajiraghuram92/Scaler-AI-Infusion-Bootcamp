// Chat state for one bot + one user + one thread.
// Sends messages, reads the SSE stream, handles graph interrupts,
// and records a client-side trace of every run (for the Run trace panel).

import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ChatEvent, type Interrupt, type ResumeValue } from "../api";
import { loadJson, loadString, newId, saveJson, saveString } from "../storage";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "tool" | "notice";
  text: string;
  at: number;
  toolStatus?: "running" | "done";
  detail?: string;
  /** Set on tool rows when the matching "end" event arrives. */
  endedAt?: number;
}

export type RunKind = "chat" | "resume";
export type RunOutcome = "done" | "interrupted" | "error" | "stopped";

export interface RunRecord {
  id: string;
  kind: RunKind;
  /** What started the run: the user message, or the resume action. */
  label: string;
  request: unknown;
  startedAt: number;
  firstTokenAt?: number;
  endedAt?: number;
  outcome?: RunOutcome;
  events: TraceEvent[];
}

export interface TraceEvent {
  id: string;
  at: number;
  event: ChatEvent;
}

export interface SavedThread {
  threadId: string;
  title: string;
  startedAt: number;
  updatedAt: number;
  messages: ChatMessage[];
  interrupt: Interrupt | null;
  runs: RunRecord[];
}

const MAX_SAVED_THREADS = 50;

const threadsKey = (botId: string, userId: string) => `helpbots:threads:${botId}:${userId}`;
const activeThreadKey = (botId: string, userId: string) => `helpbots:activeThread:${botId}:${userId}`;

function deriveTitle(messages: ChatMessage[]): string {
  const firstUser = messages.find((m) => m.role === "user" && m.text.trim().length > 0);
  if (!firstUser) return "New conversation";
  const singleLine = firstUser.text.trim().replace(/\s+/g, " ");
  return singleLine.length > 60 ? `${singleLine.slice(0, 57)}…` : singleLine;
}

function latestTimestamp(startedAt: number, messages: ChatMessage[], runs: RunRecord[]): number {
  let latest = startedAt;
  for (const m of messages) {
    const t = m.endedAt ?? m.at;
    if (t > latest) latest = t;
  }
  for (const r of runs) {
    const t = r.endedAt ?? r.startedAt;
    if (t > latest) latest = t;
  }
  return latest;
}

function persistThreads(botId: string, userId: string, list: SavedThread[]): void {
  const key = threadsKey(botId, userId);
  if (saveJson(key, list)) return;
  // Quota fallback: strip bulky trace runs from older threads and retry once.
  const trimmed = list.map((t, idx) => (idx < 5 ? t : { ...t, runs: [] }));
  saveJson(key, trimmed);
}

function describeResume(r: ResumeValue): string {
  switch (r.action) {
    case "approve":
      return "You approved the plan.";
    case "reject":
      return r.feedback ? `You asked for changes: "${r.feedback}"` : "You rejected the plan.";
    case "skip":
      return "You skipped the questions (defaults will be used).";
    case "submit": {
      const parts = Object.entries(r.values)
        .filter(([, v]) => v.trim() !== "")
        .map(([k, v]) => `${k}: ${v}`);
      return parts.length ? `You shared: ${parts.join(", ")}` : "You submitted no details.";
    }
  }
}

export function useChat(botId: string, userId: string | null) {
  const [threadId, setThreadId] = useState<string>(() => newId());
  const [startedAt, setStartedAt] = useState<number>(() => Date.now());
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [interrupt, setInterrupt] = useState<Interrupt | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [runs, setRuns] = useState<RunRecord[]>([]);
  const [threads, setThreads] = useState<SavedThread[]>([]);

  const abortRef = useRef<AbortController | null>(null);
  // Id of the assistant bubble currently receiving tokens; null = start a new bubble.
  const openAssistantRef = useRef<string | null>(null);
  // Tracks which `${botId}:${userId}` has completed initial hydration so we don't overwrite storage early.
  const hydratedForRef = useRef<string | null>(null);

  const patchRun = useCallback((runId: string, fn: (r: RunRecord) => RunRecord) => {
    setRuns((rs) => rs.map((r) => (r.id === runId ? fn(r) : r)));
  }, []);

  const applyEvent = useCallback((ev: ChatEvent, at: number) => {
    switch (ev.type) {
      case "token": {
        const openId = openAssistantRef.current;
        if (openId) {
          setMessages((m) => m.map((x) => (x.id === openId ? { ...x, text: x.text + ev.text } : x)));
        } else {
          const id = newId();
          openAssistantRef.current = id;
          setMessages((m) => [...m, { id, role: "assistant", text: ev.text, at }]);
        }
        return;
      }
      case "tool": {
        openAssistantRef.current = null;
        if (ev.status === "start") {
          setMessages((m) => [
            ...m,
            { id: newId(), role: "tool", text: ev.name, detail: ev.detail, toolStatus: "running", at },
          ]);
        } else {
          setMessages((m) => {
            const copy = [...m];
            for (let i = copy.length - 1; i >= 0; i--) {
              const x = copy[i];
              if (x.role === "tool" && x.text === ev.name && x.toolStatus === "running") {
                copy[i] = { ...x, toolStatus: "done", detail: ev.detail ?? x.detail, endedAt: at };
                break;
              }
            }
            return copy;
          });
        }
        return;
      }
      case "interrupt":
        openAssistantRef.current = null;
        setInterrupt(ev.interrupt);
        return;
      case "error":
        setError(ev.message);
        return;
      case "done":
        openAssistantRef.current = null;
        return;
    }
  }, []);

  const run = useCallback(
    async (
      kind: RunKind,
      label: string,
      request: unknown,
      start: (signal: AbortSignal) => AsyncGenerator<ChatEvent>,
    ) => {
      const controller = new AbortController();
      abortRef.current = controller;
      openAssistantRef.current = null;
      setStreaming(true);
      setError(null);

      const runId = newId();
      setRuns((rs) => [...rs, { id: runId, kind, label, request, startedAt: Date.now(), events: [] }]);

      let outcome: RunOutcome = "done";
      try {
        for await (const ev of start(controller.signal)) {
          const at = Date.now();
          applyEvent(ev, at);
          if (ev.type === "interrupt") outcome = "interrupted";
          if (ev.type === "error") outcome = "error";
          patchRun(runId, (r) => ({
            ...r,
            firstTokenAt: r.firstTokenAt ?? (ev.type === "token" ? at : undefined),
            events: [...r.events, { id: newId(), at, event: ev }],
          }));
        }
      } catch (e) {
        if (controller.signal.aborted) {
          outcome = "stopped";
          // Only note it when the user pressed Stop; New chat / unmount clear the ref first.
          if (abortRef.current === controller) {
            setMessages((m) => [...m, { id: newId(), role: "notice", text: "Stopped.", at: Date.now() }]);
          }
        } else {
          outcome = "error";
          setError(e instanceof Error ? e.message : String(e));
        }
      } finally {
        patchRun(runId, (r) => ({ ...r, endedAt: Date.now(), outcome }));
        if (abortRef.current === controller) abortRef.current = null;
        openAssistantRef.current = null;
        setStreaming(false);
      }
    },
    [applyEvent, patchRun],
  );

  const send = useCallback(
    (text: string) => {
      const message = text.trim();
      if (!message || !userId || streaming || interrupt) return;
      setMessages((m) => [...m, { id: newId(), role: "user", text: message, at: Date.now() }]);
      const request = { thread_id: threadId, message };
      void run("chat", message, request, (signal) => api.chat({ botId, userId, threadId, message }, signal));
    },
    [botId, userId, threadId, streaming, interrupt, run],
  );

  const respond = useCallback(
    (resume: ResumeValue) => {
      if (!interrupt || !userId || streaming) return;
      const interruptId = interrupt.id;
      setInterrupt(null);
      const label = describeResume(resume);
      setMessages((m) => [...m, { id: newId(), role: "notice", text: label, at: Date.now() }]);
      const request = { thread_id: threadId, interrupt_id: interruptId, resume };
      void run("resume", label, request, (signal) =>
        api.resume({ botId, userId, threadId, interruptId, resume }, signal),
      );
    },
    [botId, userId, threadId, interrupt, streaming, run],
  );

  const stop = useCallback(() => abortRef.current?.abort(), []);

  const resetActiveThread = useCallback(() => {
    const running = abortRef.current;
    abortRef.current = null;
    running?.abort();
    openAssistantRef.current = null;
    setThreadId(newId());
    setStartedAt(Date.now());
    setMessages([]);
    setInterrupt(null);
    setError(null);
    setRuns([]);
  }, []);

  const newChat = useCallback(() => {
    resetActiveThread();
    if (userId) saveString(activeThreadKey(botId, userId), "");
  }, [botId, userId, resetActiveThread]);

  const selectThread = useCallback(
    (targetId: string) => {
      if (!userId || streaming) return;
      const target = threads.find((t) => t.threadId === targetId);
      if (!target) return;
      const running = abortRef.current;
      abortRef.current = null;
      running?.abort();
      openAssistantRef.current = null;
      setThreadId(target.threadId);
      setStartedAt(target.startedAt);
      setMessages(target.messages);
      setInterrupt(target.interrupt ?? null);
      setError(null);
      setRuns(target.runs ?? []);
      saveString(activeThreadKey(botId, userId), target.threadId);
    },
    [botId, userId, streaming, threads],
  );

  const deleteThread = useCallback(
    (targetId: string) => {
      if (!userId || streaming) return;
      const remaining = threads.filter((t) => t.threadId !== targetId);
      setThreads(remaining);
      persistThreads(botId, userId, remaining);
      if (targetId === threadId) {
        resetActiveThread();
        saveString(activeThreadKey(botId, userId), "");
      }
    },
    [botId, userId, streaming, threads, threadId, resetActiveThread],
  );

  const clearHistory = useCallback(() => {
    if (!userId || streaming) return;
    setThreads([]);
    saveJson(threadsKey(botId, userId), []);
    resetActiveThread();
    saveString(activeThreadKey(botId, userId), "");
  }, [botId, userId, streaming, resetActiveThread]);

  // Hydrate saved conversations whenever botId or userId changes.
  useEffect(() => {
    const running = abortRef.current;
    abortRef.current = null;
    running?.abort();
    openAssistantRef.current = null;

    if (!userId) {
      hydratedForRef.current = null;
      setThreads([]);
      resetActiveThread();
      return;
    }

    const raw = loadJson<SavedThread[]>(threadsKey(botId, userId), []);
    const sorted = (Array.isArray(raw) ? raw : [])
      .filter((t) => t && typeof t.threadId === "string" && Array.isArray(t.messages))
      .sort((a, b) => b.updatedAt - a.updatedAt)
      .slice(0, MAX_SAVED_THREADS);
    setThreads(sorted);

    const activeId = loadString(activeThreadKey(botId, userId));
    const active = (activeId ? sorted.find((t) => t.threadId === activeId) : undefined) ?? sorted[0];
    if (active) {
      setThreadId(active.threadId);
      setStartedAt(active.startedAt);
      setMessages(active.messages);
      setInterrupt(active.interrupt ?? null);
      setError(null);
      setRuns(active.runs ?? []);
      saveString(activeThreadKey(botId, userId), active.threadId);
    } else {
      setThreadId(newId());
      setStartedAt(Date.now());
      setMessages([]);
      setInterrupt(null);
      setError(null);
      setRuns([]);
    }
    hydratedForRef.current = `${botId}:${userId}`;
  }, [botId, userId, resetActiveThread]);

  // Auto-persist non-empty active thread for the current (botId, userId).
  useEffect(() => {
    if (!userId || hydratedForRef.current !== `${botId}:${userId}` || messages.length === 0) return;
    const entry: SavedThread = {
      threadId,
      title: deriveTitle(messages),
      startedAt,
      updatedAt: latestTimestamp(startedAt, messages, runs),
      messages,
      interrupt,
      runs,
    };
    setThreads((prev) => {
      const next = [entry, ...prev.filter((t) => t.threadId !== threadId)]
        .sort((a, b) => b.updatedAt - a.updatedAt)
        .slice(0, MAX_SAVED_THREADS);
      persistThreads(botId, userId, next);
      return next;
    });
    saveString(activeThreadKey(botId, userId), threadId);
  }, [botId, userId, threadId, startedAt, messages, interrupt, runs]);

  // Abort any open stream when the page unmounts.
  useEffect(
    () => () => {
      const running = abortRef.current;
      abortRef.current = null;
      running?.abort();
    },
    [],
  );

  return {
    threadId,
    startedAt,
    messages,
    interrupt,
    streaming,
    error,
    runs,
    threads,
    send,
    respond,
    stop,
    newChat,
    selectThread,
    deleteThread,
    clearHistory,
    dismissError: () => setError(null),
  };
}

export type ChatController = ReturnType<typeof useChat>;
