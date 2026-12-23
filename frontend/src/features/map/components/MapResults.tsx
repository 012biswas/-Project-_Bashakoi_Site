import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import type { components } from "@/api/schema";
import { ListingCard } from "@/shared/components/ListingCard";
import { EmptyState } from "@/shared/ui/EmptyState";

export function MapResults({
  items,
  selectedId,
  onSelect,
}: {
  items: components["schemas"]["ListingCard"][];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  const { t } = useTranslation();
  if (!items.length) return <EmptyState title={t("browse.empty")} description={t("browse.relax")} />;
  return (
    <ul className="flex flex-col gap-2">
      {items.map((listing) => (
        <li key={listing.listing_id}>
          <button type="button" className="w-full text-left" onClick={() => onSelect(listing.listing_id)}>
            <ListingCard listing={listing} selected={listing.listing_id === selectedId} />
          </button>
          {listing.listing_id === selectedId ? (
            <Link to={`/app/browse/listings/${listing.listing_id}`} className="block px-3 py-1 text-sm text-primary underline">
              {t("listing.viewDetails")}
            </Link>
          ) : null}
        </li>
      ))}
    </ul>
  );
}
