import type { HTMLAttributes } from "react";

import { cn } from "@/shared/lib/cn";

/** The large rounded container. Nothing smaller than this is rounded. */
export function Panel({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("rounded-panel border border-border bg-surface p-5", className)} {...props} />;
}
