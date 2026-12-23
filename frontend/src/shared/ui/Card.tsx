import type { HTMLAttributes } from "react";

import { cn } from "@/shared/lib/cn";

/** Content row or tile inside a Panel. */
export function Card({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("rounded-row border border-border bg-card p-4", className)} {...props} />;
}
