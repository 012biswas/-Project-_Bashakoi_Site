import type { UseFormRegisterReturn } from "react-hook-form";
import { useTranslation } from "react-i18next";

const ROLES = ["tenant", "host"] as const;

export function RolePicker({ field }: { field: UseFormRegisterReturn }) {
  const { t } = useTranslation();
  return (
    <fieldset className="flex flex-col gap-1 text-sm">
      <legend className="mb-1 text-muted">{t("auth.role")}</legend>
      <div className="grid grid-cols-2 gap-2">
        {ROLES.map((role) => (
          <label key={role} className="cursor-pointer">
            <input type="radio" value={role} className="peer sr-only" {...field} />
            <span className="block h-full border border-border bg-card p-3 peer-checked:border-primary peer-checked:bg-surface-alt peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:outline-primary">
              <span className="block">{t(`auth.role.${role}`)}</span>
              <span className="block text-xs text-muted">{t(`auth.role.${role}.hint`)}</span>
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
