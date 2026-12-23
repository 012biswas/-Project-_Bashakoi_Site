import type { UseFormReturn } from "react-hook-form";
import { useTranslation } from "react-i18next";

import type { components } from "@/api/schema";
import type { ListingFormValues } from "@/features/listings-manage/components/formModel";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";
import { Input } from "@/shared/ui/Input";
import { Select } from "@/shared/ui/Select";

export function PhotosStep({
  form,
  media,
  files,
  onFiles,
  onRemove,
}: {
  form: UseFormReturn<ListingFormValues>;
  media: components["schemas"]["MediaResponse"][];
  files: File[];
  onFiles: (files: File[]) => void;
  onRemove?: (mediaId: string) => void;
}) {
  const { t } = useTranslation();
  const state = form.watch("state");
  return (
    <div className="flex flex-col gap-4">
      {media.length ? (
        <ul className="flex flex-wrap gap-3">
          {media.map((m) => (
            <li key={m.media_id} className="flex flex-col gap-1">
              <img src={m.url} alt={m.caption ?? ""} className="h-28 w-28 object-cover" />
              <Button variant="secondary" size="sm" onClick={() => onRemove?.(m.media_id)}>
                {t("form.remove")}
              </Button>
            </li>
          ))}
        </ul>
      ) : null}
      <Field label={t("form.photos")}>
        <Input type="file" multiple accept="image/jpeg,image/png,image/webp" className="py-2" onChange={(e) => onFiles(Array.from(e.target.files ?? []))} />
      </Field>
      {files.length ? <p className="text-sm text-muted">{files.map((f) => f.name).join(", ")}</p> : null}
      <Field label={t("form.state")} className="md:max-w-xs">
        <Select {...form.register("state")}>
          <option value="draft">{t("state.draft")}</option>
          <option value="available">{t("state.available")}</option>
          <option value="upcoming">{t("state.upcoming")}</option>
          <option value="occupied">{t("state.occupied")}</option>
        </Select>
      </Field>
      {state === "upcoming" ? (
        <Field label={t("form.availableFrom")} className="md:max-w-xs">
          <Input type="date" {...form.register("expected_available_date")} />
        </Field>
      ) : null}
    </div>
  );
}
