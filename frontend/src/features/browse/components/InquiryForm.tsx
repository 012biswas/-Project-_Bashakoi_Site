import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

import { useSendInquiry } from "@/features/chat/hooks";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";
import { Textarea } from "@/shared/ui/Textarea";

export function InquiryForm({ listingId, hostName }: { listingId: string; hostName?: string | null }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [message, setMessage] = useState("");
  const inquire = useSendInquiry(listingId);

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!message.trim()) return;
    inquire.mutate(message.trim(), { onSuccess: (res) => navigate(`/app/inbox/${res.conversation_id}`) });
  }

  return (
    <form className="flex flex-col gap-3" onSubmit={submit}>
      <Field label={t("listing.inquireTo", { name: hostName ?? t("auth.role.host") })}>
        <Textarea required placeholder={t("listing.inquirePlaceholder")} value={message} onChange={(e) => setMessage(e.target.value)} />
      </Field>
      {inquire.isError ? <p className="text-sm text-danger">{inquire.error.message}</p> : null}
      <Button type="submit" disabled={inquire.isPending}>
        {t("chat.send")}
      </Button>
    </form>
  );
}
