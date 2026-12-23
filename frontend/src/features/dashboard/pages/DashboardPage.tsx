import { useTranslation } from "react-i18next";

import { CountStrip } from "@/features/dashboard/components/CountStrip";
import { HostRows } from "@/features/dashboard/components/HostRows";
import { RecommendedRows } from "@/features/dashboard/components/RecommendedRows";
import { useDashboard } from "@/features/dashboard/hooks";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { useAuthStore } from "@/shared/stores/authStore";
import { ButtonLink } from "@/shared/ui/ButtonLink";
import { PageHeader } from "@/shared/ui/PageHeader";
import { Skeleton } from "@/shared/ui/Skeleton";

export function DashboardPage() {
  const { t } = useTranslation();
  const user = useAuthStore((state) => state.user);
  const isHost = user?.role === "host";
  const query = useDashboard();

  return (
    <section>
      <PageHeader
        title={t("dashboard.welcome", { name: user?.full_name ?? "" })}
        actions={
          isHost ? (
            <ButtonLink to="/app/listings/new">{t("dashboard.uploadListing")}</ButtonLink>
          ) : (
            <ButtonLink to="/app/browse?view=map">{t("dashboard.openMap")}</ButtonLink>
          )
        }
      />
      <LoadingBoundary query={query} skeleton={<Skeleton className="h-20 w-full" />}>
        {() => (
          <>
            <CountStrip counts={query.data?.counts ?? {}} />
            <h2 className="mb-3 text-lg">{t(isHost ? "nav.listings" : "dashboard.recommended")}</h2>
            {isHost ? <HostRows /> : <RecommendedRows items={query.data?.top_recommendations ?? []} />}
          </>
        )}
      </LoadingBoundary>
    </section>
  );
}
