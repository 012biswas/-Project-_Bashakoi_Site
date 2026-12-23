import { useTranslation } from "react-i18next";

import { HostListingRow } from "@/features/listings-manage/components/HostListingRow";
import { useMyListings } from "@/features/listings-manage/hooks";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { ButtonLink } from "@/shared/ui/ButtonLink";
import { EmptyState } from "@/shared/ui/EmptyState";
import { PageHeader } from "@/shared/ui/PageHeader";
import { Skeleton } from "@/shared/ui/Skeleton";

export function ListingsPage() {
  const { t } = useTranslation();
  const query = useMyListings();
  const upload = <ButtonLink to="/app/listings/new">{t("dashboard.uploadListing")}</ButtonLink>;

  return (
    <section>
      <PageHeader title={t("nav.listings")} actions={upload} />
      <LoadingBoundary
        query={query}
        skeleton={<Skeleton className="h-28 w-full" />}
        empty={<EmptyState title={t("browse.empty")} action={upload} />}
      >
        {() => (
          <ul className="flex flex-col gap-3">
            {(query.data ?? []).map((item) => (
              <li key={item.listing_id}>
                <HostListingRow item={item} />
              </li>
            ))}
          </ul>
        )}
      </LoadingBoundary>
    </section>
  );
}
