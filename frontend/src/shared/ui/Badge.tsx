import type { HTMLAttributes, ReactNode } from "react";

import { cn } from "@/shared/lib/cn";

export function Badge({
  className,
  children,
  ...props
}: HTMLAttributes<HTMLSpanElement> & { children?: ReactNode }) {
  return (
    <span
      className={cn("inline-flex rounded-full bg-muted/20 px-2 py-0.5 text-xs", className)}
      {...props}
    >
      {children}
    </span>
  );
}
