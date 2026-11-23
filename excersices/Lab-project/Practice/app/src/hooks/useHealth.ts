// Polls GET /api/health so the header can show whether the backend is reachable.
// In mock mode there is no backend, so it reports "mock" and never polls.

import { useEffect, useState } from "react";
import { usingMock } from "../api";

export type HealthState = "mock" | "checking" | "ok" | "down";

const INTERVAL_MS = 30_000;

export function useHealth(): { state: HealthState; checkedAt: number | null } {
  const [state, setState] = useState<HealthState>(usingMock ? "mock" : "checking");
  const [checkedAt, setCheckedAt] = useState<number | null>(null);

  useEffect(() => {
    if (usingMock) return;
    let cancelled = false;

    const check = async () => {
      try {
        const res = await fetch("/api/health", { cache: "no-store" });
        const body = res.ok ? ((await res.json()) as { status?: string }) : null;
        if (!cancelled) setState(body?.status === "ok" ? "ok" : "down");
      } catch {
        if (!cancelled) setState("down");
      } finally {
        if (!cancelled) setCheckedAt(Date.now());
      }
    };

    void check();
    const t = window.setInterval(check, INTERVAL_MS);
    return () => {
      cancelled = true;
      window.clearInterval(t);
    };
  }, []);

  return { state, checkedAt };
}
