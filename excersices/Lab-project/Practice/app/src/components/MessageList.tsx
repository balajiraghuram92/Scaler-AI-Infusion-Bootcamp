import { useEffect, useRef, type ReactNode } from "react";
import type { ChatMessage } from "../hooks/useChat";
import { CopyButton } from "./CopyButton";

interface Props {
  messages: ChatMessage[];
  streaming: boolean;
  showSteps: boolean;
  footer?: ReactNode;
}

export function MessageList({ messages, streaming, showSteps, footer }: Props) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [messages, footer]);

  const lastIsAssistant = messages[messages.length - 1]?.role === "assistant";

  return (
    <div className="chat-messages" aria-live="polite">
      {messages.map((m) => {
        if (m.role === "tool") {
          if (!showSteps) return null;
          return (
            <div key={m.id} className={`step ${m.toolStatus}`}>
              <span className="step-mark" aria-hidden>
                {m.toolStatus === "running" ? "○" : "✓"}
              </span>
              <code>{m.text}</code>
              {m.detail && <span>· {m.detail}</span>}
              {m.endedAt && <span className="step-time">{m.endedAt - m.at} ms</span>}
            </div>
          );
        }
        if (m.role === "notice") {
          return (
            <div key={m.id} className="system-message">
              {m.text}
            </div>
          );
        }
        return (
          <div key={m.id} className={`message ${m.role}-message`}>
            <div className="message-content">{m.text}</div>
            {m.role === "assistant" && m.text && (
              <div className="message-actions">
                <CopyButton text={m.text} label="Copy reply" />
              </div>
            )}
          </div>
        );
      })}
      {streaming && !lastIsAssistant && (
        <div className="message assistant-message">
          <div className="message-content typing" aria-label="Bot is working">
            <span />
            <span />
            <span />
          </div>
        </div>
      )}
      {footer}
      <div ref={endRef} />
    </div>
  );
}
