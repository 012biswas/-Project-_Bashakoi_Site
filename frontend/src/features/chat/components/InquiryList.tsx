import { useTranslation } from "react-i18next";

import { useMyInquiries, useRespondInquiry } from "@/features/chat/hooks";
import { useAuthStore } from "@/shared/stores/authStore";
import { Badge } from "@/shared/ui/Badge";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";

export function InquiryList() {
  const { t } = useTranslation();
  const isHost = useAuthStore((s) => s.user?.role === "host");
  const query = useMyInquiries();
  const respond = useRespondInquiry();
  if (!query.data?.length) return null;

  return (
    <div className="mt-8">
      <h2 className="mb-3 text-lg">{t("chat.inquiries")}</h2>
      <ul className="flex flex-col gap-3">
        {query.data.map((inquiry) => (
          <li key={inquiry.inquiry_id}>
            <Card className="flex flex-wrap items-center justify-between gap-3 text-sm">
              <div>
                <p className="flex items-center gap-2">
                  {inquiry.listing_title} <Badge>{inquiry.status}</Badge>
                </p>
                <p className="text-muted">{inquiry.message}</p>
              </div>
              {isHost && inquiry.status === "pending" ? (
                <div className="flex gap-2">
                  <Button size="sm" onClick={() => respond.mutate({ id: inquiry.inquiry_id, body: { status: "responded" } })}>
                    {t("chat.accept")}
                  </Button>
                  <Button size="sm" variant="secondary" onClick={() => respond.mutate({ id: inquiry.inquiry_id, body: { status: "declined" } })}>
                    {t("chat.decline")}
                  </Button>
                </div>
              ) : null}
            </Card>
          </li>
        ))}
      </ul>
    </div>
  );
}
