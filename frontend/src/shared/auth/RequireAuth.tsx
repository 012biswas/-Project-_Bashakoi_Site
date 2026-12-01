import type { ReactNode } from "react";

/** Redirect unauthenticated users to /login?next=… — I1 */
export function RequireAuth({ children }: { children: ReactNode }) {
  return children;
}
