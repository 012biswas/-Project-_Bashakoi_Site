import type { ReactNode } from "react";

import { ErrorState } from "@/shared/ui/ErrorState";
import { EmptyState } from "@/shared/ui/EmptyState";

type QueryLike = {
  isPending?: boolean;
  isError?: boolean;
  isSuccess?: boolean;
  error?: { message?: string } | null;
  data?: unknown;
  refetch?: () => void;
};

export function LoadingBoundary({
  query,
  skeleton,
  empty,
  children,
}: {
  query: QueryLike;
  skeleton: ReactNode;
  empty?: ReactNode;
  children: (data: unknown) => ReactNode;
}) {
  if (query.isPending) return skeleton;
  if (query.isError) {
    return (
      <ErrorState
        message={query.error?.message ?? "Something went wrong"}
        onRetry={query.refetch}
      />
    );
  }
  if (query.data == null || (Array.isArray(query.data) && query.data.length === 0)) {
    return empty ?? <EmptyState title="Nothing here yet" />;
  }
  return children(query.data);
}
