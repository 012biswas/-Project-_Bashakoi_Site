export function RatingStars({ value, count }: { value: number; count?: number }) {
  return (
    <span className="text-sm">
      ★ {value.toFixed(1)}
      {count != null ? ` (${count})` : null}
    </span>
  );
}
