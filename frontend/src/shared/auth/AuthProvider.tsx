import type { ReactNode } from "react";

/** Silent refresh + GET /me on load — I1 */
export function AuthProvider({ children }: { children: ReactNode }) {
  return children;
}
