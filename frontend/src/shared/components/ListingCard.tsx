import { formatMoney } from "@/shared/lib/format";

type ListingLike = {
  title?: string;
  monthly_rent?: number;
  host_name?: string | null;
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
      <div className="font-medium">{listing.title ?? "Listing"}</div>
      {listing.monthly_rent != null ? <div>{formatMoney(listing.monthly_rent)}</div> : null}
      {listing.host_name ? <div className="text-muted">Posted by {listing.host_name}</div> : null}
    </div>
  );
}
