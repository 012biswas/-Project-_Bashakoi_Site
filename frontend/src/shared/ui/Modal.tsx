import type { ReactNode } from "react";

export function Modal({ open, children }: { open: boolean; children?: ReactNode }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="max-w-lg rounded-lg bg-background p-4 shadow">{children}</div>
    </div>
  );
}
