import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { unwrap } from "@/api/unwrap";

export type InquiryRespond = components["schemas"]["InquiryRespond"];

export const useConversations = () =>
  useQuery({
    queryKey: ["chat", "conversations"],
    queryFn: async () => unwrap(await client.GET("/me/conversations")),
  });

export const useMessages = (conversationId: string | undefined, before?: number) =>
  useQuery({
    queryKey: ["chat", "messages", conversationId, before],
    enabled: !!conversationId,
    queryFn: async () =>
      unwrap(
        await client.GET("/conversations/{conversation_id}/messages", {
          params: { path: { conversation_id: conversationId! }, query: { before } },
        }),
      ),
  });

export function useSendMessage(conversationId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: string) =>
      unwrap(
        await client.POST("/conversations/{conversation_id}/messages", {
          params: { path: { conversation_id: conversationId } },
          body: { body },
        }),
      ),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["chat", "messages", conversationId] }),
  });
}

export function useMarkRead(conversationId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async () =>
      unwrap(
        await client.POST("/conversations/{conversation_id}/read", {
          params: { path: { conversation_id: conversationId } },
        }),
      ),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["chat", "conversations"] }),
  });
}

export function useSendInquiry(listingId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (message: string) =>
      unwrap(
        await client.POST("/listings/{listing_id}/inquiries", {
          params: { path: { listing_id: listingId } },
          body: { message },
        }),
      ),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["chat"] }),
  });
}

export const useMyInquiries = () =>
  useQuery({
    queryKey: ["me", "inquiries"],
    queryFn: async () => unwrap(await client.GET("/me/inquiries")),
  });

export function useRespondInquiry() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, body }: { id: string; body: InquiryRespond }) =>
      unwrap(
        await client.POST("/inquiries/{inquiry_id}/respond", {
          params: { path: { inquiry_id: id } },
          body,
        }),
      ),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["me", "inquiries"] }),
  });
}
