import type { UseFormReturn } from "react-hook-form";
import { useTranslation } from "react-i18next";

import type { components } from "@/api/schema";
import { OptionSelect } from "@/features/dashboard/components/OptionSelect";
import { Field } from "@/shared/ui/Field";
import { Input } from "@/shared/ui/Input";
import { Textarea } from "@/shared/ui/Textarea";

export function ProfileFields({
  form,
  role,
}: {
  form: UseFormReturn<components["schemas"]["ProfileUpdate"]>;
  role?: string;
}) {
  const { t } = useTranslation();
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Field label={t("auth.fullName")}>
        <Input required {...form.register("full_name")} />
      </Field>
      <Field label={t("profile.displayName")}>
        <Input {...form.register("display_name")} />
      </Field>
      <Field label={t("profile.phone")}>
        <Input placeholder="017XXXXXXXX" {...form.register("phone")} />
      </Field>
      {role === "tenant" ? (
        <>
          <OptionSelect label="profile.gender" prefix="profile.gender" values={["undisclosed", "male", "female", "other"]} field={form.register("gender")} />
          <OptionSelect label="profile.household" prefix="profile.household" values={["", "bachelor", "family", "couple"]} field={form.register("household_type")} />
        </>
      ) : null}
      {role === "host" ? (
        <OptionSelect label="profile.provider" prefix="profile.provider" values={["owner", "manager", "authorized_representative"]} field={form.register("provider_type")} />
      ) : null}
      <Field label={t("profile.bio")} className="md:col-span-2">
        <Textarea {...form.register("bio")} />
      </Field>
    </div>
  );
}
