import { useEffect, useRef, type ReactNode } from "react";
import type { ChatMessage } from "../hooks/useChat";

interface Props {
  messages: ChatMessage[];
  streaming: boolean;
  footer?: ReactNode;
}

export function MessageList({ messages, streaming, footer }: Props) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [messages, footer]);

  return (
    <div className="messages" aria-live="polite">
      {messages.map((m) => {
        if (m.role === "tool") {
          return (
            <div key={m.id} className={`tool ${m.toolStatus}`}>
              <span className="tool-dot" aria-hidden />
              <code>{m.text}</code>
              {m.detail && <span className="muted"> · {m.detail}</span>}
              <span className="tool-status">{m.toolStatus === "running" ? "running…" : "done"}</span>
            </div>
          );
        }
        if (m.role === "notice") {
          return (
            <div key={m.id} className="notice">
              {m.text}
            </div>
          );
        }
        return (
          <div key={m.id} className={`bubble ${m.role}`}>
            {m.text}
          </div>
        );
      })}
      {streaming && <div className="typing" aria-label="Bot is working">•••</div>}
      {footer}
      <div ref={endRef} />
    </div>
  );
}
