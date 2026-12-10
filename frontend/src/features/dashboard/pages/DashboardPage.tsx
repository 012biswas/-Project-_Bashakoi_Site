import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { StatCard } from "@/shared/components/StatCard";
import { useAuthStore } from "@/shared/stores/authStore";
import { Badge } from "@/shared/ui/Badge";
import { Button } from "@/shared/ui/Button";

export function DashboardPage() {
  const { t } = useTranslation();
  const user = useAuthStore((state) => state.user);
  const isHost = user?.role === "host";
  const cards = isHost
    ? [
        { label: t("dashboard.host.listings"), value: "—" },
        { label: t("dashboard.host.interested"), value: "—" },
      ]
    : [
        { label: t("dashboard.tenant.saved"), value: "—" },
        { label: t("dashboard.tenant.favorites"), value: "—" },
      ];

  return (
    <section className="p-6">
      <h1 className="text-xl font-semibold">
        {t("dashboard.welcome", { name: user?.full_name ?? "" })}
      </h1>
      {user ? (
        <p className="mt-2">
          <Badge>{t(`auth.role.${user.role}`, { defaultValue: user.role })}</Badge>
        </p>
      ) : null}

      <div className="mt-6 flex flex-wrap gap-3">
        {isHost ? (
          <>
            <Link to="/app/listings/new">
              <Button type="button">{t("dashboard.uploadListing")}</Button>
            </Link>
            <Link to="/app/listings">
              <Button type="button">{t("dashboard.viewListings")}</Button>
            </Link>
          </>
        ) : (
          <Link to="/app/browse">
            <Button type="button">{t("dashboard.browseListings")}</Button>
          </Link>
        )}
        <Link to="/app/inbox">
          <Button type="button">{t("dashboard.openInbox")}</Button>
        </Link>
        <Link to="/app/profile">
          <Button type="button">{t("nav.profile")}</Button>
        </Link>
        <Link to="/app/settings">
          <Button type="button">{t("nav.settings")}</Button>
        </Link>
      </div>

      <div className="mt-6 grid gap-3 sm:grid-cols-2">
        {cards.map((card) => (
          <StatCard key={card.label} label={card.label} value={card.value} />
        ))}
      </div>
    </section>
  );
}
