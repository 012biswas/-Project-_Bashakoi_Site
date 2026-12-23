import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { client } from "@/api/client";
import type { operations } from "@/api/schema";
import { unwrap } from "@/api/unwrap";

export type MarkerParams = NonNullable<operations["map_markers"]["parameters"]["query"]>;

/** Same filter model as browse; the server caps at 500 markers and sets `truncated`. */
export const useMarkers = (params: MarkerParams) =>
  useQuery({
    queryKey: ["map", "markers", params],
    placeholderData: keepPreviousData,
    queryFn: async () => unwrap(await client.GET("/map/markers", { params: { query: params } })),
  });

export const useAreaGeometry = () =>
  useQuery({
    queryKey: ["map", "areas"],
    staleTime: 60 * 60 * 1000,
    queryFn: async () => unwrap(await client.GET("/map/areas")),
  });

export const useHeatmap = (metric?: "density" | "rent") =>
  useQuery({
    queryKey: ["map", "heatmap", metric],
    queryFn: async () => unwrap(await client.GET("/map/heatmap", { params: { query: { metric } } })),
  });

/** The card for a clicked marker that is not on the current result page. */
export const useListingById = (id: string | null) =>
  useQuery({
    queryKey: ["browse", "listings", "by-id", id],
    enabled: id !== null,
    queryFn: async () =>
      unwrap(await client.GET("/browse/listings", { params: { query: { ids: [id!] } } })),
  });
