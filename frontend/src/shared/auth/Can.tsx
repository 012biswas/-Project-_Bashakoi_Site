import type { ReactNode } from "react";

import { useCan } from "@/shared/auth/useCan";

export function Can({ cap, children }: { cap: string; children: ReactNode }) {
  const allowed = useCan(cap);
  if (!allowed) return null;
  return children;
}
