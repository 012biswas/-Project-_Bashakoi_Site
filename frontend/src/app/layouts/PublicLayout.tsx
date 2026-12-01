import { Outlet } from "react-router-dom";

import { PageTransition } from "@/shared/components/PageTransition";

export function PublicLayout() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="border-b border-border px-4 py-3">
        <a href="/" className="text-lg font-semibold text-primary">
          BashaKoi
        </a>
      </header>
      <main>
        <PageTransition>
          <Outlet />
        </PageTransition>
      </main>
    </div>
  );
}
