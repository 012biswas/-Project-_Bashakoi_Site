import type { ReactNode } from "react";

import { Thumbnail } from "@/shared/components/Thumbnail";
import { cn } from "@/shared/lib/cn";

/** The dashboard/search row: square thumbnail on the left, details, actions on the right. */
export function ListingRow({
  cover,
  title,
  meta,
  aside,
  selected,
}: {
  cover?: string | null;
  title: ReactNode;
  meta?: ReactNode;
  aside?: ReactNode;
  selected?: boolean;
}) {
  return (
    <div
      className={cn(
        "flex items-center gap-4 rounded-row border bg-card p-3 text-sm transition-colors",
        selected ? "border-primary" : "border-border hover:border-primary",
      )}
    >
      <Thumbnail url={cover} />
      <div className="min-w-0 flex-1">
        <div className="truncate text-base">{title}</div>
        <div className="mt-1 text-muted">{meta}</div>
      </div>
      {aside ? <div className="flex shrink-0 flex-col items-end gap-2">{aside}</div> : null}
    </div>
  );
}
