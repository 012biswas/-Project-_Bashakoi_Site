import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { InquiryList } from "@/features/chat/components/InquiryList";
import { useConversations } from "@/features/chat/hooks";
import { LoadingBoundary } from "@/shared/components/LoadingBoundary";
import { Badge } from "@/shared/ui/Badge";
import { Card } from "@/shared/ui/Card";
import { EmptyState } from "@/shared/ui/EmptyState";
import { PageHeader } from "@/shared/ui/PageHeader";
import { Skeleton } from "@/shared/ui/Skeleton";

export function InboxPage() {
  const { t } = useTranslation();
  const query = useConversations();

  return (
    <section>
      <PageHeader title={t("nav.inbox")} />
      <LoadingBoundary
        query={query}
        skeleton={<Skeleton className="h-20 w-full" />}
        empty={<EmptyState title={t("chat.empty")} />}
      >
        {() => (
          <ul className="flex flex-col gap-3">
            {(query.data ?? []).map((c) => (
              <li key={c.conversation_id}>
                <Link to={`/app/inbox/${c.conversation_id}`} className="block">
                  <Card className="flex items-center justify-between gap-3 text-sm hover:border-primary">
                    <div className="min-w-0">
                      <p>{c.counterparty_name}</p>
                      <p className="truncate text-muted">{c.last_message ?? c.listing_title}</p>
                    </div>
                    {c.unread_count ? <Badge className="bg-accent text-accent-fg">{c.unread_count}</Badge> : null}
                  </Card>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </LoadingBoundary>
      <InquiryList />
    </section>
  );
}
