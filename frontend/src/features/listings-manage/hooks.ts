import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { unwrap } from "@/api/unwrap";

export type ListingCreate = components["schemas"]["ListingCreate"];
export type ListingUpdate = components["schemas"]["ListingUpdate"];

const KEY = ["me", "listings"] as const;

export const useMyListings = () =>
  useQuery({ queryKey: KEY, queryFn: async () => unwrap(await client.GET("/me/listings")) });

export const useListing = (id: string | undefined) =>
  useQuery({
    queryKey: ["listing", id],
    enabled: !!id,
    queryFn: async () =>
      unwrap(await client.GET("/listings/{listing_id}", { params: { path: { listing_id: id! } } })),
  });

export const useInterested = (id: string | undefined) =>
  useQuery({
    queryKey: ["listing", id, "interested"],
    enabled: !!id,
    queryFn: async () =>
      unwrap(
        await client.GET("/listings/{listing_id}/interested", { params: { path: { listing_id: id! } } }),
      ),
  });

export function useCreateListing() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: ListingCreate) => unwrap(await client.POST("/listings", { body })),
    onSuccess: () => qc.invalidateQueries({ queryKey: KEY }),
  });
}

export function useUpdateListing(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: ListingUpdate) =>
      unwrap(await client.PATCH("/listings/{listing_id}", { params: { path: { listing_id: id } }, body })),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: KEY });
      void qc.invalidateQueries({ queryKey: ["listing", id] });
    },
  });
}

export function useDeleteListing() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(await client.DELETE("/listings/{listing_id}", { params: { path: { listing_id: id } } })),
    onSuccess: () => qc.invalidateQueries({ queryKey: KEY }),
  });
}

export function useChangeState(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: components["schemas"]["StateChangeRequest"]) =>
      unwrap(await client.POST("/listings/{listing_id}/state", { params: { path: { listing_id: id } }, body })),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: KEY });
      void qc.invalidateQueries({ queryKey: ["listing", id] });
    },
  });
}

/** Upload one image; the server strips EXIF and re-encodes. */
export function useUploadMedia(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (file: File) => {
      const body = new FormData();
      body.append("file", file);
      return unwrap(
        await client.POST("/listings/{listing_id}/media", {
          params: { path: { listing_id: id } },
          body: body as never,
          bodySerializer: (b) => b as unknown as FormData,
        }),
      );
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["listing", id] }),
  });
}

export function useDeleteMedia(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (mediaId: string) =>
      unwrap(
        await client.DELETE("/listings/{listing_id}/media/{media_id}", {
          params: { path: { listing_id: id, media_id: mediaId } },
        }),
      ),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["listing", id] }),
  });
}
