// Opt-in admin actions for bots with `adminOps` in config/bots.ts (today: embed pending RAG docs).
// The admin key is kept in sessionStorage only and sent as X-Admin-Key.
// No database or Azure credentials ever reach the browser.

import { useState, type FormEvent } from "react";
import { api, type IngestResult } from "../api";
import { loadSessionString, saveSessionString } from "../storage";

interface Props {
  botId: string;
}

const keyFor = (botId: string) => `helpbots.adminKey.${botId}`;

export function AdminOpsPanel({ botId }: Props) {
  const [adminKey, setAdminKey] = useState(() => loadSessionString(keyFor(botId)) ?? "");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [last, setLast] = useState<{ result: IngestResult; at: Date } | null>(null);

  const changeKey = (value: string) => {
    setAdminKey(value);
    saveSessionString(keyFor(botId), value.trim());
  };

  const sync = async (e: FormEvent) => {
    e.preventDefault();
    const key = adminKey.trim();
    if (!key || running) return;
    setRunning(true);
    setError(null);
    try {
      setLast({ result: await api.triggerIngest(botId, key), at: new Date() });
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setRunning(false);
    }
  };

  // Numeric fields of the result, e.g. indexed and batches.
  const counts = last
    ? Object.entries(last.result).filter((e): e is [string, number] => typeof e[1] === "number")
    : [];

  return (
    <form className="admin-ops" onSubmit={sync}>
      <p className="section-description">
        Embed travel tips that have no vector yet. Needs the server's admin key, kept for this tab only.
      </p>

      <label className="setup-label" htmlFor="admin-key">
        Admin key
      </label>
      <input
        id="admin-key"
        type="password"
        autoComplete="off"
        spellCheck={false}
        value={adminKey}
        placeholder="X-Admin-Key"
        disabled={running}
        onChange={(e) => changeKey(e.target.value)}
      />

      <div className="actions">
        <button type="submit" className="btn primary" disabled={!adminKey.trim() || running}>
          {running ? "Syncing…" : "Sync Embeddings"}
        </button>
      </div>

      {error && (
        <div className="admin-ops-alert" role="alert">
          {error}
        </div>
      )}

      {last && !error && (
        <div className="admin-ops-result" role="status">
          <div>
            Status: <strong>{last.result.status}</strong>
          </div>
          {counts.map(([k, v]) => (
            <div key={k}>
              {k}: <strong>{v}</strong>
            </div>
          ))}
          <div>at {last.at.toLocaleTimeString()}</div>
        </div>
      )}
    </form>
  );
}
