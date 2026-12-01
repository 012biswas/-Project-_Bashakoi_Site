import type { ReactNode } from "react";

/** Framer Motion page transition — stub wrapper for I0 */
export function PageTransition({ children }: { children: ReactNode }) {
  return <div className="animate-in fade-in duration-150">{children}</div>;
}
