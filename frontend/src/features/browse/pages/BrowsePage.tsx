import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router-dom";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { ListingCard } from "@/shared/components/ListingCard";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Input } from "@/shared/ui/Input";
import { Select } from "@/shared/ui/Select";
import { Skeleton } from "@/shared/ui/Skeleton";

type Listing = components["schemas"]["ListingCard"];

export function BrowsePage() {
  const { t } = useTranslation();
  const [params, setParams] = useSearchParams();

  const areaId = params.get("area_id") ? Number(params.get("area_id")) : undefined;
  const rentMin = params.get("rent_min") ? Number(params.get("rent_min")) : undefined;
  const rentMax = params.get("rent_max") ? Number(params.get("rent_max")) : undefined;
  const bedroomsMin = params.get("bedrooms_min") ? Number(params.get("bedrooms_min")) : undefined;
  const typeCode = params.get("type_code") || undefined;

  const refQuery = useQuery({
    queryKey: ["meta", "reference"],
    queryFn: async () => {
      const { data } = await client.GET("/meta/reference");
      return data ?? { areas: [], property_types: [] };
    },
  });

  const query = useQuery({
    queryKey: ["browse", "listings", { areaId, rentMin, rentMax, bedroomsMin, typeCode }],
    queryFn: async (): Promise<Listing[]> => {
      const { data, error } = await client.GET("/browse/listings", {
        params: {
          query: {
            page: 1,
            page_size: 20,
            area_id: areaId,
            rent_min: rentMin,
            rent_max: rentMax,
            bedrooms_min: bedroomsMin,
            type_code: typeCode,
          },
        },
      });
      if (!data) {
        throw new Error(String(error ?? "Could not load listings"));
      }
      return data.items;
    },
  });

  function setFilter(key: string, val: string) {
    const next = new URLSearchParams(params);
    if (val) next.set(key, val);
    else next.delete(key);
    setParams(next, { replace: true });
  }

  return (
    <section className="p-6">
      <h1 className="mb-4 text-xl font-semibold">{t("nav.browse")}</h1>

      <div className="mb-6 grid gap-2 sm:grid-cols-5">
        <Select value={params.get("area_id") ?? ""} onChange={(e) => setFilter("area_id", e.target.value)}>
          <option value="">All areas</option>
          {(refQuery.data?.areas ?? []).map((a) => (
            <option key={a.area_id} value={a.area_id}>
              {a.name}
            </option>
          ))}
        </Select>
        <Select value={params.get("type_code") ?? ""} onChange={(e) => setFilter("type_code", e.target.value)}>
          <option value="">All types</option>
          {(refQuery.data?.property_types ?? []).map((pt) => (
            <option key={pt.code} value={pt.code}>
              {pt.name}
            </option>
          ))}
        </Select>
        <Input
          type="number"
          placeholder="Min rent"
          value={params.get("rent_min") ?? ""}
          onChange={(e) => setFilter("rent_min", e.target.value)}
        />
        <Input
          type="number"
          placeholder="Max rent"
          value={params.get("rent_max") ?? ""}
          onChange={(e) => setFilter("rent_max", e.target.value)}
        />
        <Input
          type="number"
          placeholder="Min beds"
          value={params.get("bedrooms_min") ?? ""}
          onChange={(e) => setFilter("bedrooms_min", e.target.value)}
        />
      </div>

      <LoadingBoundary
        query={query}
        skeleton={<Skeleton className="h-24 w-full" />}
        empty={<EmptyState title={t("browse.empty")} />}
      >
        {(data) => (
          <div className="grid gap-3">
            {(data as Listing[]).map((listing) => (
              <Link key={listing.listing_id} to={`/app/browse/listings/${listing.listing_id}`}>
                <ListingCard listing={listing} />
              </Link>
            ))}
          </div>
        )}
      </LoadingBoundary>
    </section>
  );
}
