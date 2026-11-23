// Right panel: client-side trace of every /chat and /resume run in this thread.
// Shows the request, each SSE event with its offset from run start, and per-run timings.
// This is what the browser received, not a server-side trace (use LangSmith for that).

import type { ChatEvent } from "../api";
import type { RunRecord } from "../hooks/useChat";

interface Props {
  runs: RunRecord[];
}

function ms(n: number | undefined): string {
  if (n === undefined) return "—";
  return n < 1000 ? `${n} ms` : `${(n / 1000).toFixed(2)} s`;
}

function summarize(ev: ChatEvent): string {
  switch (ev.type) {
    case "token":
      return JSON.stringify(ev.text);
    case "tool":
      return `${ev.name} ${ev.status}${ev.detail ? ` · ${ev.detail}` : ""}`;
    case "interrupt":
      return `${ev.interrupt.kind}: ${ev.interrupt.title}`;
    case "error":
      return ev.message;
    case "done":
      return "stream closed";
  }
}

/** Collapse runs of consecutive token events into one row, so the log stays readable. */
function rows(run: RunRecord) {
  const out: { key: string; offset: number; type: ChatEvent["type"]; text: string; raw: unknown; count?: number }[] = [];
  for (const e of run.events) {
    const offset = e.at - run.startedAt;
    const last = out[out.length - 1];
    if (e.event.type === "token" && last?.type === "token") {
      last.text += e.event.text;
      last.count = (last.count ?? 1) + 1;
      continue;
    }
    out.push({
      key: e.id,
      offset,
      type: e.event.type,
      text: e.event.type === "token" ? e.event.text : summarize(e.event),
      raw: e.event,
    });
  }
  return out;
}

export function TracePanel({ runs }: Props) {
  const totalEvents = runs.reduce((n, r) => n + r.events.length, 0);
  const last = runs[runs.length - 1];

  return (
    <div className="trace">
      <p className="section-description">
        Every request this conversation sent, and each event the browser received back. Server-side detail is in
        LangSmith.
      </p>
      <div className="stat-grid">
        <Stat label="Runs" value={String(runs.length)} />
        <Stat label="Events" value={String(totalEvents)} />
        <Stat
          label="First token"
          value={last?.firstTokenAt ? ms(last.firstTokenAt - last.startedAt) : "—"}
          title="Latest run: time from request to first token event"
        />
        <Stat
          label="Duration"
          value={last?.endedAt ? ms(last.endedAt - last.startedAt) : last ? "running" : "—"}
          title="Latest run: total stream time"
        />
      </div>

      <div className="trace-body">
        {runs.length === 0 ? (
          <p className="empty-note">No requests yet. Send a message and it will appear here.</p>
        ) : (
          [...runs].reverse().map((run, i) => (
            <details key={run.id} className="run" open={i === 0}>
              <summary>
                <span className={`run-kind ${run.kind}`}>{run.kind === "chat" ? "POST /chat" : "POST /resume"}</span>
                <span className="run-label" title={run.label}>
                  {run.label}
                </span>
                <span className={`run-outcome ${run.outcome ?? "running"}`}>{run.outcome ?? "running"}</span>
              </summary>
              <div className="run-meta">
                <span>{new Date(run.startedAt).toLocaleTimeString()}</span>
                <span>{run.events.length} events</span>
                <span>{run.endedAt ? ms(run.endedAt - run.startedAt) : "…"}</span>
              </div>
              <details className="raw">
                <summary>Request body</summary>
                <pre>{JSON.stringify(run.request, null, 2)}</pre>
              </details>
              <ol className="event-log">
                {rows(run).map((r) => (
                  <li key={r.key} className={`ev ${r.type}`}>
                    <span className="ev-time">+{ms(r.offset)}</span>
                    <span className="ev-type">{r.type}</span>
                    <span className="ev-text" title={r.text}>
                      {r.type === "token" ? `${r.count ?? 1} chunks · ${r.text.trim().slice(0, 80)}` : r.text}
                    </span>
                  </li>
                ))}
              </ol>
            </details>
          ))
        )}
      </div>
    </div>
  );
}

function Stat({ label, value, title }: { label: string; value: string; title?: string }) {
  return (
    <div className="stat" title={title}>
      <span className="stat-value">{value}</span>
      <span className="stat-label">{label}</span>
    </div>
  );
}
