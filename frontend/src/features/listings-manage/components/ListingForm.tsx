import { useState, type FormEvent } from "react";
import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";

import type { components } from "@/api/schema";
import { useReference } from "@/features/browse/hooks";
import { BasicsStep } from "@/features/listings-manage/components/BasicsStep";
import { DetailsStep } from "@/features/listings-manage/components/DetailsStep";
import { STEPS, STEP_FIELDS, type ListingFormValues } from "@/features/listings-manage/components/formModel";
import { LocationStep } from "@/features/listings-manage/components/LocationStep";
import { PhotosStep } from "@/features/listings-manage/components/PhotosStep";
import { Stepper } from "@/features/listings-manage/components/Stepper";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { Button } from "@/shared/ui/Button";
import { Skeleton } from "@/shared/ui/Skeleton";

type Props = {
  initial: ListingFormValues;
  media?: components["schemas"]["MediaResponse"][];
  error?: string | null;
  onRemoveMedia?: (mediaId: string) => void;
  onSave: (values: ListingFormValues, files: File[]) => Promise<void>;
};

/** Create and edit share this: one step on screen at a time. */
export function ListingForm({ initial, media = [], error, onRemoveMedia, onSave }: Props) {
  const { t } = useTranslation();
  const [step, setStep] = useState(0);
  const [files, setFiles] = useState<File[]>([]);
  const reference = useReference();
  const form = useForm<ListingFormValues>({ defaultValues: initial });
  const last = step === STEPS.length - 1;

  async function goTo(next: number) {
    if (next <= step || (await form.trigger(STEP_FIELDS[STEPS[step] ?? "basics"]))) setStep(next);
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!last) return void goTo(step + 1);
    void form.handleSubmit(
      (values) => onSave(values, files),
      (errors) => setStep(STEPS.findIndex((s) => STEP_FIELDS[s].some((field) => field in errors))),
    )();
  }

  return (
    <LoadingBoundary query={reference} skeleton={<Skeleton className="h-64 w-full" />}>
      {() => (
        <form noValidate onSubmit={submit}>
          <Stepper current={step} onSelect={(i) => void goTo(i)} />
          {STEPS[step] === "basics" ? <BasicsStep form={form} types={reference.data?.property_types ?? []} /> : null}
          {STEPS[step] === "location" ? <LocationStep form={form} areas={reference.data?.areas ?? []} /> : null}
          {STEPS[step] === "details" ? <DetailsStep form={form} /> : null}
          {STEPS[step] === "photos" ? (
            <PhotosStep form={form} media={media} files={files} onFiles={setFiles} onRemove={onRemoveMedia} />
          ) : null}
          {error ? <p className="mt-4 text-sm text-danger">{error}</p> : null}
          <div className="mt-6 flex justify-between border-t border-border pt-4">
            <Button variant="secondary" disabled={step === 0} onClick={() => setStep(step - 1)}>
              {t("common.back")}
            </Button>
            <Button key={last ? "save" : "next"} type="submit" disabled={form.formState.isSubmitting}>
              {t(last ? "common.save" : "common.next")}
            </Button>
          </div>
        </form>
      )}
    </LoadingBoundary>
  );
}
