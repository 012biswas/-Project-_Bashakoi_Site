import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { useTheme, type ThemeMode } from "@/shared/hooks/useTheme";
import { Checkbox } from "@/shared/ui/Checkbox";
import { Select } from "@/shared/ui/Select";

type SettingsUpdate = components["schemas"]["SettingsUpdate"];

export function SettingsPage() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const { theme, setTheme } = useTheme();

  const query = useQuery({
    queryKey: ["me", "settings"],
    queryFn: async () => {
      const { data, error } = await client.GET("/me/settings");
      if (!data) throw new Error(String(error ?? "Failed to load settings"));
      return data;
    },
  });

  const mutation = useMutation({
    mutationFn: async (body: SettingsUpdate) => {
      const { data, error } = await client.PATCH("/me/settings", { body });
      if (!data) throw new Error(String(error ?? "Failed to save settings"));
      return data;
    },
    onSuccess: (data) => {
      qc.setQueryData(["me", "settings"], data);
    },
  });

  function onThemeChange(next: ThemeMode) {
    setTheme(next);
    mutation.mutate({ theme: next });
  }

  return (
    <section className="mx-auto max-w-md p-6">
      <h1 className="text-xl font-semibold">{t("settings.title")}</h1>

      <div className="mt-6 flex flex-col gap-4">
        <label className="text-sm">
          {t("settings.selectTheme")}
          <Select
            value={theme === "dark" ? "dark" : "light"}
            onChange={(e) => onThemeChange(e.target.value as ThemeMode)}
          >
            <option value="light">{t("settings.theme.light")}</option>
            <option value="dark">{t("settings.theme.dark")}</option>
          </Select>
        </label>

        <label className="flex items-center gap-2 text-sm">
          <Checkbox
            checked={query.data?.email_notifications ?? true}
            onChange={(e) => mutation.mutate({ email_notifications: e.target.checked })}
          />
          {t("settings.emailNotifications")}
        </label>

        <label className="flex items-center gap-2 text-sm">
          <Checkbox
            checked={query.data?.push_notifications ?? true}
            onChange={(e) => mutation.mutate({ push_notifications: e.target.checked })}
          />
          {t("settings.pushNotifications")}
        </label>
      </div>
    </section>
  );
}
