import { useTranslation } from "react-i18next";

import { HostListingRow } from "@/features/listings-manage/components/HostListingRow";
import { useMyListings } from "@/features/listings-manage/hooks";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Skeleton } from "@/shared/ui/Skeleton";

export function HostRows() {
  const { t } = useTranslation();
  const query = useMyListings();
  return (
    <LoadingBoundary
      query={query}
      skeleton={<Skeleton className="h-28 w-full" />}
      empty={<EmptyState title={t("browse.empty")} />}
    >
      {() => (
        <ul className="flex flex-col gap-3">
          {(query.data ?? []).slice(0, 4).map((item) => (
            <li key={item.listing_id}>
              <HostListingRow item={item} />
            </li>
          ))}
        </ul>
      )}
    </LoadingBoundary>
  );
}
