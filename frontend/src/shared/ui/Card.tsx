import type { HTMLAttributes, ReactNode } from "react";

import { cn } from "@/shared/lib/cn";

export function Card({
  className,
  children,
  ...props
}: HTMLAttributes<HTMLDivElement> & { children?: ReactNode }) {
  return (
    <div className={cn("rounded-lg border border-border p-4", className)} {...props}>
      {children}
    </div>
  );
}
