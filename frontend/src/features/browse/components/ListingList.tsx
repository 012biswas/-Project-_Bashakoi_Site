import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import type { components } from "@/api/schema";
import { ListingCard } from "@/shared/components/ListingCard";
import { EmptyState } from "@/shared/ui/EmptyState";

export function ListingList({ items }: { items: components["schemas"]["ListingCard"][] }) {
  const { t } = useTranslation();
  if (!items.length) return <EmptyState title={t("browse.empty")} description={t("browse.relax")} />;
  return (
    <ul className="flex flex-col gap-3">
      {items.map((listing) => (
        <li key={listing.listing_id}>
          <Link to={`/app/browse/listings/${listing.listing_id}`} className="block">
            <ListingCard listing={listing} />
          </Link>
        </li>
      ))}
    </ul>
  );
}
