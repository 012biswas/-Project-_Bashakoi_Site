import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { unwrap } from "@/api/unwrap";

export type Handover = components["schemas"]["HandoverRequest"];

export const useMyBookings = () =>
  useQuery({
    queryKey: ["me", "bookings"],
    queryFn: async () => unwrap(await client.GET("/me/bookings")),
  });

export const useMyTenancies = () =>
  useQuery({
    queryKey: ["me", "tenancies"],
    queryFn: async () => unwrap(await client.GET("/me/tenancies")),
  });

function useInvalidating<V, R>(fn: (v: V) => Promise<R>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["me"] });
      void qc.invalidateQueries({ queryKey: ["browse"] });
    },
  });
}

export const useCreateBooking = (listingId: string) =>
  useInvalidating(async (note?: string) =>
    unwrap(
      await client.POST("/listings/{listing_id}/bookings", {
        params: { path: { listing_id: listingId } },
        body: { note: note ?? null },
      }),
    ),
  );

export const useActOnBooking = () =>
  useInvalidating(async ({ id, action }: { id: string; action: "confirm" | "cancel" }) =>
    unwrap(
      await client.PATCH("/bookings/{booking_id}", {
        params: { path: { booking_id: id } },
        body: { action },
      }),
    ),
  );

export const useHandover = () =>
  useInvalidating(async ({ id, body }: { id: string; body: Handover }) =>
    unwrap(
      await client.POST("/bookings/{booking_id}/handover", {
        params: { path: { booking_id: id } },
        body,
      }),
    ),
  );

export const useEndTenancy = () =>
  useInvalidating(async (id: string) =>
    unwrap(
      await client.POST("/tenancies/{tenancy_id}/end", { params: { path: { tenancy_id: id } } }),
    ),
  );
