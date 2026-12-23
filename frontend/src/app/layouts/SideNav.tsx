import { useTranslation } from "react-i18next";
import { NavLink } from "react-router-dom";

import type { NavItem } from "@/app/layouts/nav.config";
import { cn } from "@/shared/lib/cn";

export function SideNav({ items, compact }: { items: NavItem[]; compact?: boolean }) {
  const { t } = useTranslation();
  return (
    <nav className={cn("flex", compact ? "justify-around" : "flex-col gap-1")}>
      {items.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === "/app/admin"}
          className={({ isActive }) =>
            cn(
              "flex items-center transition-colors",
              compact ? "flex-1 flex-col gap-1 py-2 text-xs" : "gap-3 px-3 py-2 text-sm",
              isActive ? "bg-surface-alt text-primary" : "text-muted hover:text-foreground",
            )
          }
        >
          <Icon aria-hidden className="h-4 w-4" />
          {t(label)}
        </NavLink>
      ))}
    </nav>
  );
}
