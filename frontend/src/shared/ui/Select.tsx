import type { SelectHTMLAttributes } from "react";

import { cn } from "@/shared/lib/cn";

export function Select({ className, children, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn("w-full rounded-md border border-border bg-background px-3 py-2 text-sm", className)}
      {...props}
    >
      {children}
    </select>
  );
}
