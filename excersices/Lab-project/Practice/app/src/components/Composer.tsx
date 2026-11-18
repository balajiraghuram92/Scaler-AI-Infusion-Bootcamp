import { useState, type FormEvent, type KeyboardEvent } from "react";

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

  const submit = (e?: FormEvent) => {
    e?.preventDefault();
    if (disabled || !text.trim()) return;
    onSend(text);
    setText("");
  };

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <form className="composer" onSubmit={submit}>
      <textarea
        rows={1}
        value={text}
        placeholder={disabled && disabledReason ? disabledReason : placeholder}
        disabled={disabled}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={onKeyDown}
        aria-label="Message"
      />
      {streaming ? (
        <button type="button" className="btn" onClick={onStop}>
          Stop
        </button>
      ) : (
        <button type="submit" className="btn primary" disabled={disabled || !text.trim()}>
          Send
        </button>
      )}
    </form>
  );
}
