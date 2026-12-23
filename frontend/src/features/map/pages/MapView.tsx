import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { MapCanvas } from "@/features/map/components/MapCanvas";
import { MapResults } from "@/features/map/components/MapResults";
import { useListingById, useMarkers, type MarkerParams } from "@/features/map/hooks";
import type { components } from "@/api/schema";
import { ListingCard } from "@/shared/components/ListingCard";
import { formatMoneyShort } from "@/shared/lib/format";
import { Button } from "@/shared/ui/Button";

/** Results on the left, map on the right (stacked on phones). Same filters as the list view. */
export function MapView({
  params,
  items,
  onSearchArea,
}: {
  params: MarkerParams;
  items: components["schemas"]["ListingCard"][];
  onSearchArea: (bbox: string | undefined) => void;
}) {
  const { t } = useTranslation();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [bounds, setBounds] = useState<string | null>(null);
  const markers = useMarkers(params);
  const offList = selectedId !== null && !items.some((i) => i.listing_id === selectedId);
  const extra = useListingById(offList ? selectedId : null).data?.items[0];
  const pins = (markers.data?.markers ?? []).map((m) => ({
    id: m.listing_id,
    lat: m.latitude,
    lng: m.longitude,
    label: formatMoneyShort(m.monthly_rent),
  }));

  return (
    <div className="flex flex-col-reverse gap-3 lg:flex-row">
      <div className="lg:h-[36rem] lg:w-[26rem] lg:shrink-0 lg:overflow-y-auto">
        <MapResults items={items} selectedId={selectedId} onSelect={setSelectedId} />
      </div>
      <div className="relative h-[24rem] flex-1 border border-border lg:h-[36rem]">
        <MapCanvas pins={pins} selectedId={selectedId} onSelect={setSelectedId} onBounds={setBounds} />
        <div className="absolute right-2 top-2 flex gap-2">
          {bounds ? <Button onClick={() => onSearchArea(bounds)}>{t("map.searchArea")}</Button> : null}
          {params.bbox ? (
            <Button variant="secondary" onClick={() => onSearchArea(undefined)}>
              {t("map.clearArea")}
            </Button>
          ) : null}
        </div>
        {markers.isError ? <p className="absolute bottom-2 left-2 bg-surface p-2 text-sm text-danger">{markers.error.message}</p> : null}
        {markers.data?.truncated ? <p className="absolute bottom-2 left-2 bg-surface p-2 text-xs">{t("map.truncated")}</p> : null}
        {offList && extra ? (
          <Link to={`/app/browse/listings/${extra.listing_id}`} className="absolute inset-x-2 bottom-2">
            <ListingCard listing={extra} selected />
          </Link>
        ) : null}
      </div>
    </div>
  );
}
