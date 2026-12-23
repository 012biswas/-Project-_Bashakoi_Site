import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { unwrap } from "@/api/unwrap";

export type ModerationCreate = components["schemas"]["ModerationCreate"];
export type ReportUpdate = components["schemas"]["ReportUpdate"];
export type VerificationDecision = components["schemas"]["VerificationDecision"];

type Paged = { page?: number; page_size?: number };

export const useAdminOverview = () =>
  useQuery({ queryKey: ["admin", "overview"], queryFn: async () => unwrap(await client.GET("/admin/overview")) });

export const useAdminUsers = (query: Paged = {}) =>
  useQuery({
    queryKey: ["admin", "users", query],
    queryFn: async () => unwrap(await client.GET("/admin/users", { params: { query } })),
  });

export const useAdminInteractions = (query: Paged = {}) =>
  useQuery({
    queryKey: ["admin", "interactions", query],
    queryFn: async () => unwrap(await client.GET("/admin/interactions", { params: { query } })),
  });

export const useAdminTransactions = (query: Paged = {}) =>
  useQuery({
    queryKey: ["admin", "transactions", query],
    queryFn: async () => unwrap(await client.GET("/admin/transactions", { params: { query } })),
  });

export const useAdminReports = (query: Paged = {}) =>
  useQuery({
    queryKey: ["admin", "reports", query],
    queryFn: async () => unwrap(await client.GET("/admin/reports", { params: { query } })),
  });

export const useAuditLog = (query: Paged = {}) =>
  useQuery({
    queryKey: ["admin", "audit", query],
    queryFn: async () => unwrap(await client.GET("/admin/audit-log", { params: { query } })),
  });

export const useVerificationRequests = (query: Paged = {}) =>
  useQuery({
    queryKey: ["admin", "verifications", query],
    queryFn: async () =>
      unwrap(await client.GET("/admin/verification-requests", { params: { query } })),
  });

function useAdminMutation<V, R>(fn: (v: V) => Promise<R>) {
  const qc = useQueryClient();
  return useMutation({ mutationFn: fn, onSuccess: () => qc.invalidateQueries({ queryKey: ["admin"] }) });
}

export const useUpdateReport = () =>
  useAdminMutation(async ({ id, body }: { id: string; body: ReportUpdate }) =>
    unwrap(
      await client.PATCH("/admin/reports/{report_id}", { params: { path: { report_id: id } }, body }),
    ),
  );

export const useModerate = () =>
  useAdminMutation(async (body: ModerationCreate) =>
    unwrap(await client.POST("/admin/moderation-actions", { body })),
  );

export const useDecideVerification = () =>
  useAdminMutation(async ({ id, body }: { id: string; body: VerificationDecision }) =>
    unwrap(
      await client.POST("/admin/verification-requests/{request_id}/decision", {
        params: { path: { request_id: id } },
        body,
      }),
    ),
  );

export const useVerifyListing = () =>
  useAdminMutation(async ({ id, body }: { id: string; body: components["schemas"]["ListingVerify"] }) =>
    unwrap(
      await client.POST("/admin/listings/{listing_id}/verify", { params: { path: { listing_id: id } }, body }),
    ),
  );

/** Short-lived signed URL for an NID image; fetch it only when the admin opens it. */
export async function nidDocumentUrl(requestId: string): Promise<string> {
  const doc = unwrap(
    await client.GET("/admin/verification-requests/{request_id}/document", {
      params: { path: { request_id: requestId } },
    }),
  );
  return doc.url;
}
