import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { client } from "@/api/client";
import type { components, operations } from "@/api/schema";
import { unwrap } from "@/api/unwrap";

export type BrowseParams = NonNullable<operations["browse_search_listings"]["parameters"]["query"]>;
export type SavedSearchCreate = components["schemas"]["SavedSearchCreate"];

export const useReference = () =>
  useQuery({
    queryKey: ["meta", "reference"],
    staleTime: 60 * 60 * 1000,
    queryFn: async () => unwrap(await client.GET("/meta/reference")),
  });

export const useBrowse = (params: BrowseParams) =>
  useQuery({
    queryKey: ["browse", "listings", params],
    placeholderData: keepPreviousData,
    queryFn: async () => unwrap(await client.GET("/browse/listings", { params: { query: params } })),
  });

export const useListingDetail = (id: string | undefined) =>
  useQuery({
    queryKey: ["browse", "listing", id],
    enabled: !!id,
    queryFn: async () =>
      unwrap(
        await client.GET("/browse/listings/{listing_id}", {
          params: { path: { listing_id: id! } },
        }),
      ),
  });

export const useHosts = (params: Record<string, unknown> = {}) =>
  useQuery({
    queryKey: ["browse", "hosts", params],
    queryFn: async () => unwrap(await client.GET("/browse/hosts", { params: { query: params } })),
  });

export const useHostDetail = (id: string | undefined) =>
  useQuery({
    queryKey: ["browse", "host", id],
    enabled: !!id,
    queryFn: async () =>
      unwrap(await client.GET("/browse/hosts/{host_id}", { params: { path: { host_id: id! } } })),
  });

/** Fire-and-forget engagement event (view, dwell, share…). The server decides bounces. */
export async function recordEvent(
  listingId: string,
  body: components["schemas"]["EventCreate"],
): Promise<void> {
  await client.POST("/browse/listings/{listing_id}/events", {
    params: { path: { listing_id: listingId } },
    body,
  });
}

export const useFavorites = (page = 1) =>
  useQuery({
    queryKey: ["me", "favorites", page],
    queryFn: async () =>
      unwrap(await client.GET("/me/favorites", { params: { query: { page } } })),
  });

export function useToggleFavorite() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, on }: { id: string; on: boolean }) =>
      on
        ? unwrap(await client.PUT("/me/favorites/{listing_id}", { params: { path: { listing_id: id } } }))
        : unwrap(await client.DELETE("/me/favorites/{listing_id}", { params: { path: { listing_id: id } } })),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["me", "favorites"] });
      void qc.invalidateQueries({ queryKey: ["browse"] });
    },
  });
}

export const useSavedSearches = () =>
  useQuery({
    queryKey: ["me", "saved-searches"],
    queryFn: async () => unwrap(await client.GET("/me/saved-searches")),
  });

export function useSaveSearch() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: SavedSearchCreate) =>
      unwrap(await client.POST("/me/saved-searches", { body })),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["me", "saved-searches"] }),
  });
}

export function useDeleteSavedSearch() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(await client.DELETE("/me/saved-searches/{search_id}", { params: { path: { search_id: id } } })),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["me", "saved-searches"] }),
  });
}

export const useRecommendedListings = () =>
  useQuery({
    queryKey: ["recommendations", "listings"],
    queryFn: async () => unwrap(await client.GET("/recommendations/listings")),
  });
