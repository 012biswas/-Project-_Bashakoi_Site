import { useTranslation } from "react-i18next";

import { ListingRow } from "@/shared/components/ListingRow";
import { formatMoney } from "@/shared/lib/format";
import { Badge } from "@/shared/ui/Badge";

type ListingLike = {
  title?: string;
  monthly_rent?: number;
  area_name?: string | null;
  property_type?: string | null;
  bedrooms?: number | null;
  bathrooms?: number | null;
  cover_url?: string | null;
  match_pct?: number | null;
};

export function ListingCard({ listing, selected }: { listing: ListingLike; selected?: boolean }) {
  const { t } = useTranslation();
  const facts = [
    listing.area_name,
    listing.property_type,
    listing.bedrooms != null ? t("listing.beds", { count: listing.bedrooms }) : null,
    listing.bathrooms != null ? t("listing.baths", { count: listing.bathrooms }) : null,
  ].filter(Boolean);
  return (
    <ListingRow
      selected={selected}
      cover={listing.cover_url}
      title={listing.title}
      meta={facts.join(" · ")}
      aside={
        <>
          {listing.monthly_rent != null ? <span>{formatMoney(listing.monthly_rent)}</span> : null}
          {listing.match_pct != null ? <Badge>{t("listing.match", { value: Math.round(listing.match_pct) })}</Badge> : null}
        </>
      }
    />
  );
}
