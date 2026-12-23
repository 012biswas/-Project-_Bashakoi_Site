import type { UseFormReturn } from "react-hook-form";
import { useTranslation } from "react-i18next";

import type { ListingFormValues } from "@/features/listings-manage/components/formModel";
import { Field } from "@/shared/ui/Field";
import { Input } from "@/shared/ui/Input";

export function DetailsStep({ form }: { form: UseFormReturn<ListingFormValues> }) {
  const { t } = useTranslation();
  const { errors } = form.formState;
  const required = t("form.required");
  return (
    <div className="grid gap-4 md:grid-cols-3">
      <Field label={t("filters.beds")} error={errors.bedrooms?.message}>
        <Input type="number" min={0} {...form.register("bedrooms", { required })} />
      </Field>
      <Field label={t("filters.baths")} error={errors.bathrooms?.message}>
        <Input type="number" min={0} {...form.register("bathrooms", { required })} />
      </Field>
      <Field label={t("listing.size")} error={errors.size_sqft?.message}>
        <Input type="number" min={1} {...form.register("size_sqft")} />
      </Field>
    </div>
  );
}
