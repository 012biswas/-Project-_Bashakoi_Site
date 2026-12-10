import { useCallback, useEffect, useState } from "react";

export type ThemeMode = "light" | "dark" | "device";

const STORAGE_KEY = "bashakoi-theme";

function applyTheme(mode: ThemeMode) {
  const dark =
    mode === "dark" ||
    (mode === "device" && window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
}

export function useTheme() {
  const [theme, setThemeState] = useState<ThemeMode>(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === "light" || saved === "dark" || saved === "device") return saved;
    return "light";
  });

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  const setTheme = useCallback((mode: ThemeMode) => {
    localStorage.setItem(STORAGE_KEY, mode);
    setThemeState(mode);
    applyTheme(mode);
  }, []);

  return { theme, setTheme };
}
