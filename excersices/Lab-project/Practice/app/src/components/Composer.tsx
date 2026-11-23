import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { Icon } from "./Icon";

interface Props {
  placeholder: string;
  disabled: boolean;
  disabledReason?: string;
  streaming: boolean;
  onSend: (text: string) => void;
  onStop: () => void;
}

export function Composer({ placeholder, disabled, disabledReason, streaming, onSend, onStop }: Props) {
  const [text, setText] = useState("");
  const ref = useRef<HTMLTextAreaElement>(null);

  // Grow with content, up to the CSS max-height.
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight + 2, 120)}px`;
    el.style.overflowY = el.scrollHeight > 118 ? "auto" : "hidden";
  }, [text]);

  const submit = (e?: FormEvent) => {
    e?.preventDefault();
    if (disabled || !text.trim()) return;
    onSend(text);
    setText("");
  };

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <div className="chat-input-container">
      <form className="input-wrapper" onSubmit={submit}>
        <textarea
          ref={ref}
          rows={1}
          value={text}
          maxLength={2000}
          placeholder={disabled && disabledReason ? disabledReason : placeholder}
          disabled={disabled}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={onKeyDown}
          aria-label="Message"
        />
        {streaming ? (
          <button type="button" className="send-btn" onClick={onStop} title="Stop" aria-label="Stop">
            <Icon name="stop" size={18} />
          </button>
        ) : (
          <button type="submit" className="send-btn" disabled={disabled || !text.trim()} title="Send" aria-label="Send">
            <Icon name="send" size={18} />
          </button>
        )}
      </form>
      <div className="input-info">AI-generated content may be incorrect</div>
    </div>
  );
}
