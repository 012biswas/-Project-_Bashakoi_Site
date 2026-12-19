import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { client } from "@/api/client";
import { unwrap } from "@/api/unwrap";
import { useCompareStore } from "@/shared/stores/compareStore";

/** Comparison rows for whatever is currently in the compare tray (2–4 same-kind items). */
export function useCompare() {
  const { kind, ids } = useCompareStore();
  return useQuery({
    queryKey: ["compare", kind, ids],
    enabled: kind !== null && ids.length >= 2,
    queryFn: async () => unwrap(await client.POST("/compare", { body: { kind: kind!, ids } })),
  });
}

export const useSavedComparisons = () =>
  useQuery({
    queryKey: ["me", "comparisons"],
    queryFn: async () => unwrap(await client.GET("/me/comparisons")),
  });

export function useSaveComparison() {
  const qc = useQueryClient();
  const { kind, ids } = useCompareStore();
  return useMutation({
    mutationFn: async (name: string) =>
      unwrap(await client.POST("/me/comparisons", { body: { name, kind: kind!, ids } })),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["me", "comparisons"] }),
  });
}

export function useDeleteComparison() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(
        await client.DELETE("/me/comparisons/{comparison_id}", {
          params: { path: { comparison_id: id } },
        }),
      ),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["me", "comparisons"] }),
  });
}
