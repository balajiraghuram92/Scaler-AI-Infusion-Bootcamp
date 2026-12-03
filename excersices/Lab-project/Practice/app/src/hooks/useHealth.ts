// Polls GET /api/warmup while the tab is visible and recently active so the header
// shows backend status and scale-to-zero containers stay warm during active sessions.
// In mock mode there is no backend, so it reports "mock" and never polls.

import { useEffect, useState } from "react";
import { usingMock } from "../api";

export type HealthState = "mock" | "checking" | "ok" | "down";

const INTERVAL_MS = 30_000;
const IDLE_TIMEOUT_MS = 10 * 60_000;

export function useHealth(): { state: HealthState; checkedAt: number | null } {
  const [state, setState] = useState<HealthState>(usingMock ? "mock" : "checking");
  const [checkedAt, setCheckedAt] = useState<number | null>(null);

  useEffect(() => {
    if (usingMock) return;
    let cancelled = false;
    let lastActivityAt = Date.now();
    let pausedForIdle = false;

    const check = async () => {
      if (document.visibilityState !== "visible") return;
      if (Date.now() - lastActivityAt > IDLE_TIMEOUT_MS) {
        pausedForIdle = true;
        return;
      }
      try {
        const res = await fetch("/api/warmup", { cache: "no-store" });
        const body = res.ok ? ((await res.json()) as { status?: string }) : null;
        if (!cancelled) setState(body?.status === "ok" ? "ok" : "down");
      } catch {
        if (!cancelled) setState("down");
      } finally {
        if (!cancelled) setCheckedAt(Date.now());
      }
    };

    const markActive = () => {
      lastActivityAt = Date.now();
      if (pausedForIdle && document.visibilityState === "visible") {
        pausedForIdle = false;
        void check();
      }
    };

    const handleVisibilityChange = () => {
      if (document.visibilityState === "visible") {
        lastActivityAt = Date.now();
        pausedForIdle = false;
        void check();
      }
    };

    const activityEvents = ["pointerdown", "keydown", "scroll", "focus"] as const;
    for (const evt of activityEvents) {
      window.addEventListener(evt, markActive, { passive: true });
    }
    document.addEventListener("visibilitychange", handleVisibilityChange);

    void check();
    const t = window.setInterval(check, INTERVAL_MS);
    return () => {
      cancelled = true;
      window.clearInterval(t);
      for (const evt of activityEvents) {
        window.removeEventListener(evt, markActive);
      }
      document.removeEventListener("visibilitychange", handleVisibilityChange);
    };
  }, []);

  return { state, checkedAt };
}
