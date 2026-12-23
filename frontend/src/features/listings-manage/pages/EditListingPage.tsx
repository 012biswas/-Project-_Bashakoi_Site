import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useLocation, useNavigate, useParams } from "react-router-dom";

import { fromListing, toPayload, type ListingFormValues } from "@/features/listings-manage/components/formModel";
import { ListingForm } from "@/features/listings-manage/components/ListingForm";
import { saveExtras } from "@/features/listings-manage/components/saveExtras";
import { useDeleteMedia, useListing, useUpdateListing } from "@/features/listings-manage/hooks";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { PageHeader } from "@/shared/ui/PageHeader";
import { Skeleton } from "@/shared/ui/Skeleton";

export function EditListingPage() {
  const { id = "" } = useParams<{ id: string }>();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const carried = (useLocation().state as { error?: string } | null)?.error;
  const qc = useQueryClient();
  const query = useListing(id);
  const update = useUpdateListing(id);
  const removeMedia = useDeleteMedia(id);
  const [error, setError] = useState<string | null>(carried ?? null);

  async function save(values: ListingFormValues, files: File[]) {
    setError(null);
    try {
      await update.mutateAsync(toPayload(values));
      await saveExtras(id, values, files, query.data?.state ?? "draft");
      await qc.invalidateQueries({ queryKey: ["listing", id] });
      await qc.invalidateQueries({ queryKey: ["me", "listings"] });
      navigate("/app/listings");
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <section>
      <PageHeader title={t("form.editTitle")} />
      <LoadingBoundary query={query} skeleton={<Skeleton className="h-64 w-full" />}>
        {() =>
          query.data ? (
            <ListingForm
              key={id}
              initial={fromListing(query.data)}
              media={query.data.media_items ?? []}
              error={error ?? removeMedia.error?.message}
              onRemoveMedia={(mediaId) => removeMedia.mutate(mediaId)}
              onSave={save}
            />
          ) : null
        }
      </LoadingBoundary>
    </section>
  );
}
