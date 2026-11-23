import { useEffect, useState } from "react";
import { Icon } from "./Icon";

export function CopyButton({ text, label = "Copy" }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!copied) return;
    const t = window.setTimeout(() => setCopied(false), 1500);
    return () => window.clearTimeout(t);
  }, [copied]);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
    } catch {
      /* clipboard can be blocked (non-secure context); ignore */
    }
  };

  return (
    <button type="button" className="icon-btn xs" onClick={copy} title={copied ? "Copied" : label} aria-label={label}>
      <Icon name={copied ? "check" : "copy"} size={13} />
    </button>
  );
}
