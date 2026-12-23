import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { Card } from "@/shared/ui/Card";
import { PageHeader } from "@/shared/ui/PageHeader";
import { Skeleton } from "@/shared/ui/Skeleton";

async function fetchHealth(): Promise<{ status: string }> {
  const res = await fetch("/health");
  if (!res.ok) {
    throw new Error(`Health check failed (${res.status})`);
  }
  return res.json() as Promise<{ status: string }>;
}

export function HealthPage() {
  const { t } = useTranslation();
  const query = useQuery({ queryKey: ["health"], queryFn: fetchHealth });

  return (
    <div className="mx-auto max-w-lg p-4">
      <PageHeader title={t("health.title")} />
      <LoadingBoundary query={query} skeleton={<Skeleton className="h-16 w-full" />}>
        {(data) => (
          <Card>
            <pre className="text-sm">{JSON.stringify(data, null, 2)}</pre>
          </Card>
        )}
      </LoadingBoundary>
    </div>
  );
}
