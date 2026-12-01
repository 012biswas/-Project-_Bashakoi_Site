import { Outlet } from "react-router-dom";

import { navByRole } from "@/app/layouts/nav.config";
import { PageTransition } from "@/shared/components/PageTransition";

export function DashboardLayout() {
  // Role-driven nav from GET /me — wired in I2
  const nav = navByRole.tenant;

  return (
    <div className="min-h-screen bg-background text-foreground md:flex">
      <aside className="hidden border-r border-border p-4 md:block md:w-56">
        <div className="mb-6 font-semibold text-primary">BashaKoi</div>
        <nav className="flex flex-col gap-2">
          {nav.map((item) => (
            <a key={item.to} href={item.to} className="text-sm hover:text-primary">
              {item.label}
            </a>
          ))}
        </nav>
      </aside>
      <div className="flex-1">
        <PageTransition>
          <Outlet />
        </PageTransition>
      </div>
      <nav className="fixed inset-x-0 bottom-0 flex border-t border-border bg-background md:hidden">
        {nav.slice(0, 4).map((item) => (
          <a key={item.to} href={item.to} className="flex-1 py-3 text-center text-xs">
            {item.label}
          </a>
        ))}
      </nav>
    </div>
  );
}
