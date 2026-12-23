import { useQuery } from "@tanstack/react-query";

import { client } from "@/api/client";
import { unwrap } from "@/api/unwrap";

export type Metric = "avg_rent" | "median_rent" | "listing_count" | "avg_rent_per_sqft";

export const useAnalyticsSummary = () =>
  useQuery({
    queryKey: ["analytics", "summary"],
    queryFn: async () => unwrap(await client.GET("/analytics/summary")),
  });

export const useRankedAreas = (metric: Metric = "avg_rent", order = "desc", limit = 20) =>
  useQuery({
    queryKey: ["analytics", "areas", metric, order, limit],
    queryFn: async () =>
      unwrap(await client.GET("/analytics/areas", { params: { query: { metric, order, limit } } })),
  });

export const useAreaDetail = (areaId: number | undefined) =>
  useQuery({
    queryKey: ["analytics", "area", areaId],
    enabled: areaId !== undefined,
    queryFn: async () =>
      unwrap(
        await client.GET("/analytics/areas/{area_id}", { params: { path: { area_id: areaId! } } }),
      ),
  });
