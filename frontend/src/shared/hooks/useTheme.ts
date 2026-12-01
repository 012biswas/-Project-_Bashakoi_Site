import { useCallback, useEffect, useState } from "react";

export type ThemeMode = "light" | "dark" | "device";

export function useTheme() {
  const [theme, setThemeState] = useState<ThemeMode>("device");

  const apply = useCallback((mode: ThemeMode) => {
    const dark =
      mode === "dark" ||
      (mode === "device" && window.matchMedia("(prefers-color-scheme: dark)").matches);
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }, []);

  useEffect(() => {
    apply(theme);
  }, [theme, apply]);

  const setTheme = (mode: ThemeMode) => {
    setThemeState(mode);
    // I2: PATCH /me/settings
  };

  return { theme, setTheme };
}
