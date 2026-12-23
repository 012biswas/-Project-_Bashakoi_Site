import { useEffect, useSyncExternalStore } from "react";

export type ThemeMode = "light" | "dark" | "device";

const STORAGE_KEY = "bashakoi-theme";
const listeners = new Set<() => void>();

function readMode(): ThemeMode {
  const saved = localStorage.getItem(STORAGE_KEY);
  return saved === "dark" || saved === "device" ? saved : "light";
}

function prefersDark() {
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false;
}

function applyTheme(mode: ThemeMode) {
  const dark = mode === "dark" || (mode === "device" && prefersDark());
  document.documentElement.dataset.theme = dark ? "dark" : "light";
}

function setTheme(mode: ThemeMode) {
  localStorage.setItem(STORAGE_KEY, mode);
  applyTheme(mode);
  listeners.forEach((notify) => notify());
}

function subscribe(notify: () => void) {
  listeners.add(notify);
  return () => listeners.delete(notify);
}

/** One theme for the whole app, so every toggle and canvas stays in step. */
export function useTheme() {
  const theme = useSyncExternalStore(subscribe, readMode);
  useEffect(() => applyTheme(theme), [theme]);
  const resolved: "light" | "dark" = theme === "dark" || (theme === "device" && prefersDark()) ? "dark" : "light";
  return { theme, resolved, setTheme };
}
