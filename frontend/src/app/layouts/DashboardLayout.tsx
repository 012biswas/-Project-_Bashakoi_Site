import { LogOut } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, Outlet, useNavigate } from "react-router-dom";

import { navByRole } from "@/app/layouts/nav.config";
import { SearchBar } from "@/app/layouts/SearchBar";
import { SideNav } from "@/app/layouts/SideNav";
import { useLogout } from "@/features/auth/hooks";
import { Logo } from "@/shared/brand/Logo";
import { useCan } from "@/shared/auth/useCan";
import { PageTransition } from "@/shared/components/PageTransition";
import { ThemeToggle } from "@/shared/components/ThemeToggle";
import { useAuthStore } from "@/shared/stores/authStore";
import { Button } from "@/shared/ui/Button";

/** Two floating panels: navigation on the left, content with a search bar on the right. */
export function DashboardLayout() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const user = useAuthStore((state) => state.user);
  const canBrowse = useCan("listing.browse");
  const logout = useLogout();
  const role = user?.role === "host" || user?.role === "admin" ? user.role : "tenant";
  const nav = navByRole[role];
  const onLogout = () => logout.mutate(undefined, { onSettled: () => navigate("/") });

  return (
    <div className="flex h-screen gap-4 bg-background p-2 text-foreground md:p-4">
      <aside className="hidden w-56 shrink-0 flex-col rounded-panel border border-border bg-surface p-4 md:flex">
        <Link to="/app/dashboard" className="mb-6">
          <Logo />
        </Link>
        <SideNav items={nav} />
        <div className="mt-auto pt-4">
          <p className="truncate px-3 pb-2 text-sm">{user?.full_name}</p>
          <Button variant="ghost" className="w-full justify-start px-3" onClick={onLogout}>
            <LogOut aria-hidden className="h-4 w-4" />
            {t("auth.logout")}
          </Button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden rounded-panel border border-border bg-surface">
        <div className="flex items-center gap-2 border-b border-border p-3">
          {canBrowse ? <SearchBar /> : <div className="flex-1" />}
          <ThemeToggle />
          <Button variant="ghost" size="icon" className="md:hidden" aria-label={t("auth.logout")} onClick={onLogout}>
            <LogOut aria-hidden className="h-4 w-4" />
          </Button>
        </div>
        <div className="flex-1 overflow-y-auto p-4 md:p-6">
          <PageTransition>
            <Outlet />
          </PageTransition>
        </div>
        <div className="border-t border-border md:hidden">
          <SideNav items={nav} compact />
        </div>
      </div>
    </div>
  );
}
