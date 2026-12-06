import { formatMoney } from "@/shared/lib/format";

type ListingLike = {
  title?: string;
  monthly_rent?: number;
};

export function ListingCard({
  listing,
}: {
  listing: ListingLike;
  variant?: "grid" | "row" | "compact" | "map-popup";
  selectable?: boolean;
  onFavorite?: () => void;
}) {
  return (
    <div className="rounded-lg border border-border p-3 text-sm">
      <div>{listing.title ?? "Listing"}</div>
      {listing.monthly_rent != null ? <div>{formatMoney(listing.monthly_rent)}</div> : null}
    </div>
  );
}
