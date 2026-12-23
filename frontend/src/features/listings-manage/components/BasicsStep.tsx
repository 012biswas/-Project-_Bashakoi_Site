import type { UseFormReturn } from "react-hook-form";
import { useTranslation } from "react-i18next";

import type { components } from "@/api/schema";
import type { ListingFormValues } from "@/features/listings-manage/components/formModel";
import { Field } from "@/shared/ui/Field";
import { Input } from "@/shared/ui/Input";
import { Select } from "@/shared/ui/Select";
import { Textarea } from "@/shared/ui/Textarea";

export function BasicsStep({
  form,
  types,
}: {
  form: UseFormReturn<ListingFormValues>;
  types: components["schemas"]["PropertyTypeRef"][];
}) {
  const { t } = useTranslation();
  const { errors } = form.formState;
  const required = t("form.required");
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Field label={t("form.title")} error={errors.title?.message} className="md:col-span-2">
        <Input {...form.register("title", { required, minLength: { value: 3, message: t("form.tooShort") } })} />
      </Field>
      <Field label={t("filters.type")} error={errors.type_id?.message}>
        <Select {...form.register("type_id", { required })}>
          <option value="">{t("form.choose")}</option>
          {types.map((type) => (
            <option key={type.type_id} value={type.type_id}>
              {type.name}
            </option>
          ))}
        </Select>
      </Field>
      <Field label={t("form.rent")} error={errors.monthly_rent?.message}>
        <Input type="number" min={1} {...form.register("monthly_rent", { required, min: { value: 1, message: required } })} />
      </Field>
      <Field label={t("form.description")} error={errors.description?.message} className="md:col-span-2">
        <Textarea {...form.register("description")} />
      </Field>
    </div>
  );
}
