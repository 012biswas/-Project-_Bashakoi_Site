import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { unwrap } from "@/api/unwrap";

export type RatingCreate = components["schemas"]["RatingCreate"];
export type ReportCreate = components["schemas"]["ReportCreate"];

/** Whether the current user may rate `rateeId`, and at what interaction level. */
export const useEligibility = (rateeId: string | undefined, listingId?: string) =>
  useQuery({
    queryKey: ["ratings", "eligibility", rateeId, listingId],
    enabled: !!rateeId,
    queryFn: async () =>
      unwrap(
        await client.GET("/ratings/eligibility", {
          params: { query: { ratee_id: rateeId!, listing_id: listingId } },
        }),
      ),
  });

export const useUserRatings = (userId: string | undefined, page = 1) =>
  useQuery({
    queryKey: ["ratings", "user", userId, page],
    enabled: !!userId,
    queryFn: async () =>
      unwrap(
        await client.GET("/users/{user_id}/ratings", {
          params: { path: { user_id: userId! }, query: { page } },
        }),
      ),
  });

export function useCreateRating() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: RatingCreate) => unwrap(await client.POST("/ratings", { body })),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["ratings"] }),
  });
}

export const useCreateReport = () =>
  useMutation({
    mutationFn: async (body: ReportCreate) => unwrap(await client.POST("/reports", { body })),
  });
