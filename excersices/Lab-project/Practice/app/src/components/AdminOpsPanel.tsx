// Opt-in admin operations for bots that declare `adminOps` in config/bots.ts.
// The admin key lives only in sessionStorage (cleared when the tab closes) and is sent
// as X-Admin-Key. No database or Azure credentials ever reach the browser.

import { useState } from "react";
import { api, type IngestResult } from "../api";

interface Props {
  botId: string;
}

const storageKey = (botId: string) => `adminKey:${botId}`;

function readKey(botId: string): string {
  try {
    return sessionStorage.getItem(storageKey(botId)) ?? "";
  } catch {
    return "";
  }
}

function writeKey(botId: string, value: string): void {
  try {
    if (value) sessionStorage.setItem(storageKey(botId), value);
    else sessionStorage.removeItem(storageKey(botId));
  } catch {
    // Storage can be blocked (private mode); the key still works for this render.
  }
}

/** Numeric fields of the result, e.g. { indexed: 5, batches: 1 }. */
function counts(result: IngestResult): [string, number][] {
  return Object.entries(result).filter((e): e is [string, number] => typeof e[1] === "number");
}

export function AdminOpsPanel({ botId }: Props) {
  const [adminKey, setAdminKey] = useState(() => readKey(botId));
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [last, setLast] = useState<{ result: IngestResult; at: Date } | null>(null);

  const onKeyChange = (value: string) => {
    setAdminKey(value);
    writeKey(botId, value.trim());
  };

  const sync = async () => {
    const key = adminKey.trim();
    if (!key || running) return;
    setRunning(true);
    setError(null);
    try {
      const result = await api.triggerIngest(botId, key);
      setLast({ result, at: new Date() });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Embedding sync failed. Try again later.");
    } finally {
      setRunning(false);
    }
  };

  const id = `admin-key-${botId}`;

  return (
    <div className="admin-ops">
      <p className="section-description">
        Embed travel tips that have no vector yet. Needs the server's admin key; it is kept for this tab only.
      </p>

      <label className="setup-label" htmlFor={id}>
        Admin key
      </label>
      <input
        id={id}
        type="password"
        autoComplete="off"
        spellCheck={false}
        value={adminKey}
        onChange={(e) => onKeyChange(e.target.value)}
        onKeyDown={(e) => e.key === "Enter" && sync()}
        placeholder="X-Admin-Key"
        disabled={running}
      />

      <button className="btn primary admin-ops-btn" onClick={sync} disabled={!adminKey.trim() || running}>
        {running ? "Syncing…" : "Sync Embeddings"}
      </button>

      {error && (
        <div className="admin-ops-alert" role="alert">
          {error}
        </div>
      )}

      {last && !error && (
        <div className="admin-ops-result" role="status">
          <div>
            Status: <strong>{String(last.result.status)}</strong>
          </div>
          {counts(last.result).map(([k, v]) => (
            <div key={k}>
              {k}: <strong>{v}</strong>
            </div>
          ))}
          <div className="cap-detail">at {last.at.toLocaleTimeString()}</div>
        </div>
      )}
    </div>
  );
}
