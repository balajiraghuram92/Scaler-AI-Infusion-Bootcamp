// Per-browser UI preferences (theme, display toggles), kept in localStorage.

import { useCallback, useEffect, useState } from "react";
import { loadString, saveString } from "../storage";

export type Theme = "light" | "dark";

export interface UiPrefs {
  theme: Theme;
  showSteps: boolean;
}

const KEY = "helpbots.uiPrefs";
const DEFAULTS: UiPrefs = { theme: "light", showSteps: true };

function load(): UiPrefs {
  const raw = loadString(KEY);
  if (!raw) return DEFAULTS;
  try {
    const p = { ...DEFAULTS, ...(JSON.parse(raw) as Partial<UiPrefs>) };
    return { ...p, theme: p.theme === "dark" ? "dark" : "light" };
  } catch {
    return DEFAULTS;
  }
}

// A tiny shared store so every component sees the same prefs.
let current: UiPrefs = load();
const listeners = new Set<(p: UiPrefs) => void>();

function applyTheme(theme: Theme) {
  document.documentElement.setAttribute("data-theme", theme);
}
applyTheme(current.theme);

export function usePrefs(): [UiPrefs, (patch: Partial<UiPrefs>) => void] {
  const [prefs, setPrefs] = useState(current);

  useEffect(() => {
    listeners.add(setPrefs);
    return () => {
      listeners.delete(setPrefs);
    };
  }, []);

  const update = useCallback((patch: Partial<UiPrefs>) => {
    current = { ...current, ...patch };
    saveString(KEY, JSON.stringify(current));
    if (patch.theme) applyTheme(current.theme);
    listeners.forEach((l) => l(current));
  }, []);

  return [prefs, update];
}
