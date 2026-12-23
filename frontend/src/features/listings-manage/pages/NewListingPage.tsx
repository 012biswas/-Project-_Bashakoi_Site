import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

import { emptyListing, toPayload, type ListingFormValues } from "@/features/listings-manage/components/formModel";
import { ListingForm } from "@/features/listings-manage/components/ListingForm";
import { saveExtras } from "@/features/listings-manage/components/saveExtras";
import { useCreateListing } from "@/features/listings-manage/hooks";
import { PageHeader } from "@/shared/ui/PageHeader";

export function NewListingPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const create = useCreateListing();
  const [error, setError] = useState<string | null>(null);

  async function save(values: ListingFormValues, files: File[]) {
    setError(null);
    try {
      const created = await create.mutateAsync(toPayload(values));
      try {
        await saveExtras(created.listing_id, values, files, "draft");
        navigate("/app/listings");
      } catch (err) {
        // The listing exists now; continue on the edit page so saving again cannot duplicate it.
        navigate(`/app/listings/${created.listing_id}/edit`, { state: { error: (err as Error).message } });
      }
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <section>
      <PageHeader title={t("dashboard.uploadListing")} />
      <ListingForm initial={emptyListing} error={error} onSave={save} />
    </section>
  );
}
