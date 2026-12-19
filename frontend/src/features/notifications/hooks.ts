import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { client } from "@/api/client";
import { unwrap } from "@/api/unwrap";

export const useNotifications = (page = 1) =>
  useQuery({
    queryKey: ["me", "notifications", page],
    refetchInterval: 60_000,
    queryFn: async () => unwrap(await client.GET("/me/notifications", { params: { query: { page } } })),
  });

export function useMarkNotificationsRead() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (ids: string[] | null) =>
      unwrap(await client.POST("/me/notifications/read", { body: { ids } })),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["me", "notifications"] }),
  });
}
