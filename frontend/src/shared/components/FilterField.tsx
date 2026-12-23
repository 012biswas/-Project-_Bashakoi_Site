import { useTranslation } from "react-i18next";

import type { FilterField as Config } from "@/shared/components/filterConfig";
import type { FilterValue } from "@/shared/hooks/useUrlFilters";
import { Checkbox } from "@/shared/ui/Checkbox";
import { Field } from "@/shared/ui/Field";
import { Input } from "@/shared/ui/Input";
import { Select } from "@/shared/ui/Select";

export function FilterField({
  field,
  value,
  options,
  onChange,
}: {
  field: Config;
  value: FilterValue;
  options: { value: string | number; label: string }[];
  onChange: (value: FilterValue) => void;
}) {
  const { t } = useTranslation();
  if (field.type === "toggle") {
    return (
      <div className="flex h-10 items-center self-end">
        <Checkbox
          label={t(field.label)}
          checked={value === true}
          onChange={(e) => onChange(e.target.checked || undefined)}
        />
      </div>
    );
  }
  const current = value === undefined ? "" : String(value);
  return (
    <Field label={t(field.label)}>
      {field.type === "number" ? (
        <Input type="number" min={0} value={current} onChange={(e) => onChange(e.target.value)} />
      ) : (
        <Select value={current} onChange={(e) => onChange(e.target.value)}>
          <option value="">{t("filters.any")}</option>
          {options.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </Select>
      )}
    </Field>
  );
}
