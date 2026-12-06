import { useTranslation } from "react-i18next";
import { Link, Outlet, useNavigate } from "react-router-dom";

import { navByRole } from "@/app/layouts/nav.config";
import { PageTransition } from "@/shared/components/PageTransition";
import { useAuthStore } from "@/shared/stores/authStore";

export function DashboardLayout() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const user = useAuthStore((state) => state.user);
  const clear = useAuthStore((state) => state.clear);
  const role = user?.role === "host" || user?.role === "admin" ? user.role : "tenant";
  const nav = navByRole[role];

  function logout() {
    clear();
    navigate("/");
  }

  return (
    <div className="min-h-screen bg-background text-foreground md:flex">
      <aside className="hidden border-r border-border p-4 md:block md:w-56">
        <div className="mb-2 font-semibold text-primary">BashaKoi</div>
        {user ? <p className="mb-6 text-sm text-muted">{user.full_name}</p> : null}
        <nav className="flex flex-col gap-2">
          {nav.map((item) => (
            <Link key={item.to} to={item.to} className="text-sm hover:text-primary">
              {item.label}
            </Link>
          ))}
        </nav>
        <button type="button" className="mt-6 text-sm" onClick={logout}>
          {t("auth.logout")}
        </button>
      </aside>
      <div className="flex-1 pb-16 md:pb-0">
        <PageTransition>
          <Outlet />
        </PageTransition>
      </div>
      <nav className="fixed inset-x-0 bottom-0 flex border-t border-border bg-background md:hidden">
        {nav.slice(0, 4).map((item) => (
          <Link key={item.to} to={item.to} className="flex-1 py-3 text-center text-xs">
            {item.label}
          </Link>
        ))}
      </nav>
    </div>
  );
}
