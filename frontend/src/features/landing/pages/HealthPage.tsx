import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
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
    <div className="mx-auto max-w-lg p-6">
      <h1 className="mb-4 text-xl font-semibold">{t("health.title")}</h1>
      <LoadingBoundary
        query={query}
        skeleton={<Skeleton className="h-16 w-full" />}
        empty={<p className="text-muted">No response</p>}
      >
        {(data) => (
          <pre className="rounded-md border border-border bg-background p-4 text-sm">
            {JSON.stringify(data, null, 2)}
          </pre>
        )}
      </LoadingBoundary>
    </div>
  );
}
