import { Star } from "lucide-react";

export function RatingStars({ value, count }: { value: number; count?: number }) {
  return (
    <span className="inline-flex items-center gap-1 text-sm">
      <Star aria-hidden className="h-3.5 w-3.5 fill-current text-primary" />
      {value.toFixed(1)}
      {count != null ? <span className="text-muted">({count})</span> : null}
    </span>
  );
}
