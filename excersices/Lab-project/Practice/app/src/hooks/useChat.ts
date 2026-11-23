// Chat state for one bot + one user + one thread.
// Sends messages, reads the SSE stream, handles graph interrupts,
// and records a client-side trace of every run (for the Run trace panel).

import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ChatEvent, type Interrupt, type ResumeValue } from "../api";
import { newId } from "../storage";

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

  const abortRef = useRef<AbortController | null>(null);
  // Id of the assistant bubble currently receiving tokens; null = start a new bubble.
  const openAssistantRef = useRef<string | null>(null);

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

  const newChat = useCallback(() => {
    const running = abortRef.current;
    abortRef.current = null;
    running?.abort();
    setThreadId(newId());
    setStartedAt(Date.now());
    setMessages([]);
    setInterrupt(null);
    setError(null);
    setRuns([]);
  }, []);

  // Switching bot or user starts a fresh thread.
  useEffect(() => {
    newChat();
  }, [botId, userId, newChat]);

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
    send,
    respond,
    stop,
    newChat,
    dismissError: () => setError(null),
  };
}

export type ChatController = ReturnType<typeof useChat>;
