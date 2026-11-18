// Chat state for one bot + one user + one thread.
// Sends messages, reads the SSE stream, and handles graph interrupts.

import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ChatEvent, type Interrupt, type ResumeValue } from "../api";
import { newId } from "../storage";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "tool" | "notice";
  text: string;
  toolStatus?: "running" | "done";
  detail?: string;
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
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [interrupt, setInterrupt] = useState<Interrupt | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  // Id of the assistant bubble currently receiving tokens; null = start a new bubble.
  const openAssistantRef = useRef<string | null>(null);

  const applyEvent = useCallback((ev: ChatEvent) => {
    switch (ev.type) {
      case "token": {
        const openId = openAssistantRef.current;
        if (openId) {
          setMessages((m) => m.map((x) => (x.id === openId ? { ...x, text: x.text + ev.text } : x)));
        } else {
          const id = newId();
          openAssistantRef.current = id;
          setMessages((m) => [...m, { id, role: "assistant", text: ev.text }]);
        }
        return;
      }
      case "tool": {
        openAssistantRef.current = null;
        if (ev.status === "start") {
          setMessages((m) => [
            ...m,
            { id: newId(), role: "tool", text: ev.name, detail: ev.detail, toolStatus: "running" },
          ]);
        } else {
          setMessages((m) => {
            const copy = [...m];
            for (let i = copy.length - 1; i >= 0; i--) {
              const x = copy[i];
              if (x.role === "tool" && x.text === ev.name && x.toolStatus === "running") {
                copy[i] = { ...x, toolStatus: "done", detail: ev.detail ?? x.detail };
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
    async (start: (signal: AbortSignal) => AsyncGenerator<ChatEvent>) => {
      const controller = new AbortController();
      abortRef.current = controller;
      openAssistantRef.current = null;
      setStreaming(true);
      setError(null);
      try {
        for await (const ev of start(controller.signal)) applyEvent(ev);
      } catch (e) {
        if (controller.signal.aborted) {
          // Only note it when the user pressed Stop; New chat / unmount clear the ref first.
          if (abortRef.current === controller) {
            setMessages((m) => [...m, { id: newId(), role: "notice", text: "Stopped." }]);
          }
        } else {
          setError(e instanceof Error ? e.message : String(e));
        }
      } finally {
        if (abortRef.current === controller) abortRef.current = null;
        openAssistantRef.current = null;
        setStreaming(false);
      }
    },
    [applyEvent],
  );

  const send = useCallback(
    (text: string) => {
      const message = text.trim();
      if (!message || !userId || streaming || interrupt) return;
      setMessages((m) => [...m, { id: newId(), role: "user", text: message }]);
      void run((signal) => api.chat({ botId, userId, threadId, message }, signal));
    },
    [botId, userId, threadId, streaming, interrupt, run],
  );

  const respond = useCallback(
    (resume: ResumeValue) => {
      if (!interrupt || !userId || streaming) return;
      const interruptId = interrupt.id;
      setInterrupt(null);
      setMessages((m) => [...m, { id: newId(), role: "notice", text: describeResume(resume) }]);
      void run((signal) => api.resume({ botId, userId, threadId, interruptId, resume }, signal));
    },
    [botId, userId, threadId, interrupt, streaming, run],
  );

  const stop = useCallback(() => abortRef.current?.abort(), []);

  const newChat = useCallback(() => {
    const running = abortRef.current;
    abortRef.current = null;
    running?.abort();
    setThreadId(newId());
    setMessages([]);
    setInterrupt(null);
    setError(null);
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

  return { threadId, messages, interrupt, streaming, error, send, respond, stop, newChat };
}
