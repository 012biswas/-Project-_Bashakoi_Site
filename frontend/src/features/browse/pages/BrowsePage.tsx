import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { ListingCard } from "@/shared/components/ListingCard";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Skeleton } from "@/shared/ui/Skeleton";

type Listing = components["schemas"]["ListingCard"];

async function fetchListings(): Promise<Listing[]> {
  const { data, error } = await client.GET("/browse/listings", {
    params: { query: { page: 1, page_size: 20 } },
  });
  if (!data) {
    const message =
      error && typeof error === "object" && "error" in error
        ? (error as { error?: { message?: string } }).error?.message
        : undefined;
    throw new Error(message ?? "Could not load listings");
  }
  return data.items;
}

export function BrowsePage() {
  const { t } = useTranslation();
  const query = useQuery({ queryKey: ["browse", "listings"], queryFn: fetchListings });

  return (
    <section className="p-6">
      <h1 className="mb-4 text-xl font-semibold">{t("nav.browse")}</h1>
      <LoadingBoundary
        query={query}
        skeleton={<Skeleton className="h-24 w-full" />}
        empty={<EmptyState title={t("browse.empty")} />}
      >
        {(data) => (
          <div className="grid gap-3">
            {(data as Listing[]).map((listing) => (
              <ListingCard key={listing.listing_id} listing={listing} />
            ))}
          </div>
        )}
      </LoadingBoundary>
    </section>
  );
}
