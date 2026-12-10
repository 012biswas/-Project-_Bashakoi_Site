import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { formatMoney } from "@/shared/lib/format";
import { Badge } from "@/shared/ui/Badge";
import { Button } from "@/shared/ui/Button";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Skeleton } from "@/shared/ui/Skeleton";

type HostListing = components["schemas"]["HostListingItem"];

export function ListingsPage() {
  const { t } = useTranslation();
  const qc = useQueryClient();

  const query = useQuery({
    queryKey: ["me", "listings"],
    queryFn: async () => {
      const { data, error } = await client.GET("/me/listings");
      if (!data) throw new Error(String(error ?? "Failed to load listings"));
      return data;
    },
  });

  const publish = useMutation({
    mutationFn: async (listingId: string) => {
      const { error } = await client.POST("/listings/{listing_id}/state", {
        params: { path: { listing_id: listingId } },
        body: { to: "available" },
      });
      if (error) throw new Error("Could not publish listing");
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["me", "listings"] });
    },
  });

  return (
    <section className="p-6">
      <div className="mb-4 flex items-center justify-between">
        <h1 className="text-xl font-semibold">{t("nav.listings")}</h1>
        <Link to="/app/listings/new">
          <Button type="button">{t("dashboard.uploadListing")}</Button>
        </Link>
      </div>

      <LoadingBoundary
        query={query}
        skeleton={<Skeleton className="h-24 w-full" />}
        empty={<EmptyState title={t("browse.empty")} />}
      >
        {(data) => (
          <div className="grid gap-3">
            {(data as HostListing[]).map((item) => (
              <div
                key={item.listing_id}
                className="flex items-center justify-between rounded border border-border p-3 text-sm"
              >
                <div>
                  <div className="font-medium">{item.title}</div>
                  <div>
                    {formatMoney(item.monthly_rent)} · <Badge>{item.state}</Badge>
                  </div>
                </div>
                <div className="flex gap-2">
                  {item.state !== "available" ? (
                    <Button
                      type="button"
                      disabled={publish.isPending}
                      onClick={() => publish.mutate(item.listing_id)}
                    >
                      Publish
                    </Button>
                  ) : null}
                  <Link to={`/app/listings/${item.listing_id}/edit`} className="self-center underline">
                    Edit
                  </Link>
                  <Link to={`/app/browse/listings/${item.listing_id}`} className="self-center underline">
                    View
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </LoadingBoundary>
    </section>
  );
}
