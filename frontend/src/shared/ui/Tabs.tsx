import type { ReactNode } from "react";

export function Tabs({ children }: { children?: ReactNode }) {
  return <div role="tablist">{children}</div>;
}
