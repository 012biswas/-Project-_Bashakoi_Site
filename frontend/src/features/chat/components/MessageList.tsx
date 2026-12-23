import { useTranslation } from "react-i18next";

import type { components } from "@/api/schema";
import { cn } from "@/shared/lib/cn";
import { useAuthStore } from "@/shared/stores/authStore";

export function MessageList({
  messages,
  loading,
}: {
  messages: components["schemas"]["MessageItem"][];
  loading: boolean;
}) {
  const { t } = useTranslation();
  const userId = useAuthStore((s) => s.user?.id);
  return (
    <div className="flex min-h-64 flex-col gap-2 border border-border bg-card p-3">
      {messages.map((m) => (
        <p
          key={m.message_id}
          className={cn(
            "max-w-[80%] px-3 py-2 text-sm",
            m.sender_id === userId ? "self-end bg-primary text-primary-fg" : "self-start bg-surface",
          )}
        >
          {m.body}
        </p>
      ))}
      {loading ? <p className="text-sm text-muted">{t("common.loading")}</p> : null}
    </div>
  );
}
