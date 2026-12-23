import type { ReactNode } from "react";

import { Panel } from "@/shared/ui/Panel";

export function Modal({ open, children }: { open: boolean; children?: ReactNode }) {
  if (!open) return null;
  return (
    <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <Panel className="w-full max-w-lg">{children}</Panel>
    </div>
  );
}
