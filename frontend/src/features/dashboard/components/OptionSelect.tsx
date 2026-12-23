import type { UseFormRegisterReturn } from "react-hook-form";
import { useTranslation } from "react-i18next";

import { Field } from "@/shared/ui/Field";
import { Select } from "@/shared/ui/Select";

export function OptionSelect({
  label,
  prefix,
  values,
  field,
}: {
  label: string;
  prefix: string;
  values: string[];
  field: UseFormRegisterReturn;
}) {
  const { t } = useTranslation();
  return (
    <Field label={t(label)}>
      <Select {...field}>
        {values.map((value) => (
          <option key={value} value={value}>
            {t(`${prefix}.${value || "unset"}`)}
          </option>
        ))}
      </Select>
    </Field>
  );
}
