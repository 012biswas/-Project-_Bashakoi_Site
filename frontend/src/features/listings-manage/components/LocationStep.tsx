import type { UseFormReturn } from "react-hook-form";
import { useTranslation } from "react-i18next";

import type { components } from "@/api/schema";
import type { ListingFormValues } from "@/features/listings-manage/components/formModel";
import { MapCanvas } from "@/features/map/components/MapCanvas";
import { Field } from "@/shared/ui/Field";
import { Input } from "@/shared/ui/Input";
import { Select } from "@/shared/ui/Select";

/** Fields on the left, a large map for dropping the pin on the right. */
export function LocationStep({
  form,
  areas,
}: {
  form: UseFormReturn<ListingFormValues>;
  areas: components["schemas"]["AreaRef"][];
}) {
  const { t } = useTranslation();
  const { errors } = form.formState;
  const lat = form.watch("latitude");
  const lng = form.watch("longitude");
  const pins = lat && lng ? [{ id: "pin", lat: Number(lat), lng: Number(lng) }] : [];

  function place(nextLat: number, nextLng: number) {
    form.setValue("latitude", nextLat.toFixed(6), { shouldDirty: true });
    form.setValue("longitude", nextLng.toFixed(6), { shouldDirty: true });
  }

  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <div className="flex flex-col gap-4">
        <Field label={t("form.address")} error={errors.address_line?.message}>
          <Input {...form.register("address_line", { required: t("form.required") })} />
        </Field>
        <Field label={t("filters.area")}>
          <Select {...form.register("area_id")}>
            <option value="">{t("form.areaAuto")}</option>
            {areas.map((area) => (
              <option key={area.area_id} value={area.area_id}>
                {area.name}
              </option>
            ))}
          </Select>
        </Field>
        <p className="border-l-4 border-primary pl-3 text-sm text-muted">
          {pins.length ? t("form.pinPlaced", { lat, lng }) : t("form.pinHint")}
        </p>
      </div>
      <div className="h-96 border border-border lg:col-span-2">
        <MapCanvas pins={pins} onPick={place} />
      </div>
    </div>
  );
}
