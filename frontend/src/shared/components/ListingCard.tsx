export function ListingCard(_props: {
  listing: Record<string, unknown>;
  variant?: "grid" | "row" | "compact" | "map-popup";
  selectable?: boolean;
  onFavorite?: () => void;
}) {
  return <div className="rounded-lg border border-border p-3 text-sm">ListingCard stub</div>;
}
