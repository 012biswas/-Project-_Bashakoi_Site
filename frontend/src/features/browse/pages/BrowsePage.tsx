import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";

import { ListingList } from "@/features/browse/components/ListingList";
import { useBrowse, type BrowseParams } from "@/features/browse/hooks";
import { MapView } from "@/features/map/pages/MapView";
import { FilterPanel } from "@/shared/components/FilterPanel";
import { listingFilterKeys } from "@/shared/components/filterConfig";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { useUrlFilters } from "@/shared/hooks/useUrlFilters";
import { PageHeader } from "@/shared/ui/PageHeader";
import { Pagination } from "@/shared/ui/Pagination";
import { SegmentedControl } from "@/shared/ui/SegmentedControl";
import { Skeleton } from "@/shared/ui/Skeleton";

export function BrowsePage() {
  const { t } = useTranslation();
  const [search, setSearch] = useSearchParams();
  const view = search.get("view") === "map" ? "map" : "list";
  const { filters, setFilters, reset } = useUrlFilters(listingFilterKeys);
  const { page, ...markerParams } = filters as BrowseParams;
  const query = useBrowse({ ...markerParams, page: page ?? 1, page_size: 20 });

  function setView(next: "list" | "map") {
    const params = new URLSearchParams(search);
    params.set("view", next);
    setSearch(params, { replace: true });
  }

  return (
    <section>
      <PageHeader
        title={t("nav.browse")}
        description={query.data ? t("browse.count", { count: query.data.total }) : undefined}
        actions={
          <SegmentedControl
            label={t("browse.view")}
            value={view}
            onChange={setView}
            options={[
              { value: "list", label: t("browse.list") },
              { value: "map", label: t("browse.map") },
            ]}
          />
        }
      />
      <FilterPanel filters={filters} onChange={setFilters} onReset={reset} />
      <LoadingBoundary query={query} skeleton={<Skeleton className="h-28 w-full" />}>
        {() => {
          const data = query.data;
          if (!data) return null;
          return (
            <>
              {view === "map" ? (
                <MapView params={markerParams} items={data.items} onSearchArea={(bbox) => setFilters({ bbox })} />
              ) : (
                <ListingList items={data.items} />
              )}
              <Pagination page={data.page} pageSize={data.page_size} total={data.total} onChange={(p) => setFilters({ page: p })} />
            </>
          );
        }}
      </LoadingBoundary>
    </section>
  );
}
