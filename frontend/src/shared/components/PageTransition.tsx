import type { ReactNode } from "react";
import { useLocation } from "react-router-dom";

/** Short fade on route change; disabled for reduced-motion users (styles/index.css). */
export function PageTransition({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  return (
    <div key={pathname} className="page-in">
      {children}
    </div>
  );
}
