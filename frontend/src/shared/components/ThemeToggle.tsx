import { Moon, Sun } from "lucide-react";
import { useTranslation } from "react-i18next";

import { useTheme } from "@/shared/hooks/useTheme";
import { Button } from "@/shared/ui/Button";

export function ThemeToggle() {
  const { t } = useTranslation();
  const { resolved, setTheme } = useTheme();
  const Icon = resolved === "dark" ? Sun : Moon;
  return (
    <Button
      variant="ghost"
      size="icon"
      aria-label={t("settings.toggleTheme")}
      onClick={() => setTheme(resolved === "dark" ? "light" : "dark")}
    >
      <Icon aria-hidden className="h-4 w-4" />
    </Button>
  );
}
