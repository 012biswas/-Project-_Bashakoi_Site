import { useTranslation } from "react-i18next";

import { useSettings, useUpdateSettings } from "@/features/dashboard/hooks";
import { useTheme, type ThemeMode } from "@/shared/hooks/useTheme";
import { Checkbox } from "@/shared/ui/Checkbox";
import { Field } from "@/shared/ui/Field";
import { PageHeader } from "@/shared/ui/PageHeader";
import { Select } from "@/shared/ui/Select";

export function SettingsPage() {
  const { t, i18n } = useTranslation();
  const { theme, setTheme } = useTheme();
  const query = useSettings();
  const save = useUpdateSettings();

  return (
    <section className="max-w-md">
      <PageHeader title={t("settings.title")} />
      <div className="flex flex-col gap-4">
        <Field label={t("settings.selectTheme")}>
          <Select
            value={theme}
            onChange={(e) => {
              setTheme(e.target.value as ThemeMode);
              save.mutate({ theme: e.target.value as ThemeMode });
            }}
          >
            <option value="light">{t("settings.theme.light")}</option>
            <option value="dark">{t("settings.theme.dark")}</option>
            <option value="device">{t("settings.theme.device")}</option>
          </Select>
        </Field>
        <Field label={t("settings.language")}>
          <Select
            value={i18n.language}
            onChange={(e) => {
              void i18n.changeLanguage(e.target.value);
              save.mutate({ language: e.target.value as "en" | "bn" });
            }}
          >
            <option value="en">English</option>
            <option value="bn">বাংলা</option>
          </Select>
        </Field>
        <Checkbox
          label={t("settings.emailNotifications")}
          checked={query.data?.email_notifications ?? true}
          onChange={(e) => save.mutate({ email_notifications: e.target.checked })}
        />
        <Checkbox
          label={t("settings.pushNotifications")}
          checked={query.data?.push_notifications ?? true}
          onChange={(e) => save.mutate({ push_notifications: e.target.checked })}
        />
        {save.isError ? <p className="text-sm text-danger">{save.error.message}</p> : null}
      </div>
    </section>
  );
}
