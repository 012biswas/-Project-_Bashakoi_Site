import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";

import { client } from "@/api/client";
import { unwrap } from "@/api/unwrap";
import { MessageList } from "@/features/chat/components/MessageList";
import { useSendMessage } from "@/features/chat/hooks";
import { Button } from "@/shared/ui/Button";
import { ButtonLink } from "@/shared/ui/ButtonLink";
import { Input } from "@/shared/ui/Input";
import { PageHeader } from "@/shared/ui/PageHeader";

export function ChatThreadPage() {
  const { conversationId = "" } = useParams<{ conversationId: string }>();
  const { t } = useTranslation();
  const [text, setText] = useState("");
  const send = useSendMessage(conversationId);
  const query = useQuery({
    queryKey: ["chat", "messages", conversationId],
    refetchInterval: 3000,
    queryFn: async () =>
      unwrap(
        await client.GET("/conversations/{conversation_id}/messages", {
          params: { path: { conversation_id: conversationId } },
        }),
      ),
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    if (text.trim()) send.mutate(text.trim(), { onSuccess: () => setText("") });
  }

  return (
    <section className="mx-auto max-w-2xl">
      <PageHeader
        title={t("chat.title")}
        actions={
          <ButtonLink variant="secondary" to="/app/inbox">
            {t("chat.back")}
          </ButtonLink>
        }
      />
      <MessageList messages={query.data?.items ?? []} loading={query.isPending} />
      {query.isError || send.isError ? (
        <p className="mt-2 text-sm text-danger">{(query.error ?? send.error)?.message}</p>
      ) : null}
      <form className="mt-3 flex" onSubmit={submit}>
        <Input aria-label={t("chat.placeholder")} placeholder={t("chat.placeholder")} value={text} onChange={(e) => setText(e.target.value)} />
        <Button type="submit" disabled={send.isPending}>
          {t("chat.send")}
        </Button>
      </form>
    </section>
  );
}
