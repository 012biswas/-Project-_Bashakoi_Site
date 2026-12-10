import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { useAuthStore } from "@/shared/stores/authStore";
import { Badge } from "@/shared/ui/Badge";
import { Button } from "@/shared/ui/Button";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Skeleton } from "@/shared/ui/Skeleton";

type Conversation = components["schemas"]["ConversationItem"];

export function InboxPage() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const user = useAuthStore((s) => s.user);

  const convQuery = useQuery({
    queryKey: ["chat", "conversations"],
    queryFn: async () => {
      const { data, error } = await client.GET("/me/conversations");
      if (!data) throw new Error(String(error ?? "Failed to load conversations"));
      return data;
    },
  });

  const inqQuery = useQuery({
    queryKey: ["chat", "inquiries"],
    queryFn: async () => {
      const { data } = await client.GET("/me/inquiries");
      return data ?? [];
    },
  });

  const respond = useMutation({
    mutationFn: async (args: { id: string; status: "responded" | "declined" }) => {
      await client.POST("/inquiries/{inquiry_id}/respond", {
        params: { path: { inquiry_id: args.id } },
        body: { status: args.status },
      });
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["chat", "inquiries"] });
    },
  });

  return (
    <section className="p-6">
      <h1 className="mb-4 text-xl font-semibold">{t("nav.inbox")}</h1>

      <h2 className="mb-2 text-sm font-semibold">Conversations</h2>
      <LoadingBoundary
        query={convQuery}
        skeleton={<Skeleton className="h-20 w-full" />}
        empty={<EmptyState title={t("chat.empty")} />}
      >
        {(data) => (
          <div className="grid gap-2">
            {(data as Conversation[]).map((c) => (
              <Link
                key={c.conversation_id}
                to={`/app/inbox/${c.conversation_id}`}
                className="flex items-center justify-between rounded border border-border p-3 text-sm"
              >
                <div>
                  <div className="font-medium">{c.counterparty_name}</div>
                  <div className="text-muted">{c.listing_title ?? "General"}</div>
                </div>
                <Badge>{c.message_count}</Badge>
              </Link>
            ))}
          </div>
        )}
      </LoadingBoundary>

      {(inqQuery.data ?? []).length > 0 ? (
        <div className="mt-8">
          <h2 className="mb-2 text-sm font-semibold">Inquiries</h2>
          <div className="grid gap-2">
            {(inqQuery.data ?? []).map((inq) => (
              <div
                key={inq.inquiry_id}
                className="flex items-center justify-between rounded border border-border p-3 text-sm"
              >
                <div>
                  <div className="font-medium">
                    {inq.listing_title} · <Badge>{inq.status}</Badge>
                  </div>
                  <p className="text-muted">{inq.message}</p>
                </div>
                {user?.role === "host" && inq.status === "pending" ? (
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      onClick={() => respond.mutate({ id: inq.inquiry_id, status: "responded" })}
                    >
                      Accept
                    </Button>
                    <Button
                      type="button"
                      onClick={() => respond.mutate({ id: inq.inquiry_id, status: "declined" })}
                    >
                      Decline
                    </Button>
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </section>
  );
}
