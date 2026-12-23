import type { ReactNode } from "react";

import { cn } from "@/shared/lib/cn";

export function Field({
  label,
  error,
  className,
  children,
}: {
  label: string;
  error?: string;
  className?: string;
  children: ReactNode;
}) {
  return (
    <label className={cn("flex flex-col gap-1 text-sm", className)}>
      <span className="text-muted">{label}</span>
      {children}
      {error ? <span className="text-danger">{error}</span> : null}
    </label>
  );
}
