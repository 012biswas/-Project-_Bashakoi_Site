import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";

import { client } from "@/api/client";
import { useAuthStore } from "@/shared/stores/authStore";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";

export function ChatThreadPage() {
  const { conversationId } = useParams<{ conversationId: string }>();
  const { t } = useTranslation();
  const qc = useQueryClient();
  const user = useAuthStore((s) => s.user);
  const [text, setText] = useState("");

  const query = useQuery({
    queryKey: ["chat", "messages", conversationId],
    enabled: Boolean(conversationId),
    refetchInterval: 3000,
    queryFn: async () => {
      const { data, error } = await client.GET("/conversations/{conversation_id}/messages", {
        params: { path: { conversation_id: conversationId! } },
      });
      if (!data) throw new Error(String(error ?? "Could not load messages"));
      return data;
    },
  });

  const send = useMutation({
    mutationFn: async (body: string) => {
      const { data, error } = await client.POST("/conversations/{conversation_id}/messages", {
        params: { path: { conversation_id: conversationId! } },
        body: { body },
      });
      if (!data) throw new Error(String(error ?? "Could not send message"));
      return data;
    },
    onSuccess: () => {
      setText("");
      void qc.invalidateQueries({ queryKey: ["chat", "messages", conversationId] });
    },
  });

  return (
    <section className="mx-auto flex max-w-2xl flex-col gap-4 p-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Chat</h1>
        <Link to="/app/inbox" className="text-sm underline">
          Back to inbox
        </Link>
      </div>

      <div className="flex min-h-64 flex-col gap-2 rounded border border-border p-3">
        {(query.data?.items ?? []).map((m) => {
          const mine = m.sender_id === user?.id;
          return (
            <div
              key={m.message_id}
              className={`max-w-[80%] rounded border border-border px-3 py-2 text-sm ${
                mine ? "self-end" : "self-start"
              }`}
            >
              <div>{m.body}</div>
            </div>
          );
        })}
        {query.isPending ? <p className="text-sm text-muted">{t("common.loading")}</p> : null}
      </div>

      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (text.trim()) send.mutate(text.trim());
        }}
      >
        <Input
          placeholder="Type a message…"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <Button type="submit" disabled={send.isPending}>
          {t("chat.send")}
        </Button>
      </form>
    </section>
  );
}
