import type { ReactNode } from "react";

export function Drawer({ open, children }: { open: boolean; children?: ReactNode }) {
  if (!open) return null;
  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full max-w-md border-l border-border bg-background p-4 shadow">
      {children}
    </div>
  );
}
