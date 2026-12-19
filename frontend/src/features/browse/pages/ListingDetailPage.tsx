import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";

import { client } from "@/api/client";
import { useCan } from "@/shared/auth/useCan";
import { formatMoney } from "@/shared/lib/format";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";

export function ListingDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const canInquire = useCan("inquiry.send");
  const [message, setMessage] = useState("");

  const query = useQuery({
    queryKey: ["browse", "listing", id],
    enabled: Boolean(id),
    queryFn: async () => {
      const { data, error } = await client.GET("/browse/listings/{listing_id}", {
        params: { path: { listing_id: id! } },
      });
      if (!data) throw new Error(String(error ?? "Listing not found"));
      return data;
    },
  });

  const inquire = useMutation({
    mutationFn: async () => {
      const { data, error } = await client.POST("/listings/{listing_id}/inquiries", {
        params: { path: { listing_id: id! } },
        body: { message },
      });
      if (!data) throw new Error(String(error ?? "Could not send inquiry"));
      return data;
    },
    onSuccess: (res) => {
      navigate(`/app/inbox/${res.conversation_id}`);
    },
  });

  if (query.isPending) return <p className="p-6 text-sm">{t("common.loading")}</p>;
  if (query.isError || !query.data) return <p className="p-6 text-sm text-danger">Not found</p>;

  const item = query.data;

  return (
    <section className="mx-auto max-w-2xl p-6">
      <h1 className="text-xl font-semibold">{item.title}</h1>
      <p className="mt-1 text-lg">{formatMoney(item.monthly_rent)}</p>
      {item.host_name ? <p className="mt-1 text-sm text-muted">Posted by {item.host_name}</p> : null}
      <p className="mt-1 text-sm text-muted">
        {item.area_name ?? "—"} · {item.property_type ?? "—"} · {item.bedrooms ?? 0} bed ·{" "}
        {item.bathrooms ?? 0} bath
      </p>
      {item.address_line ? <p className="mt-2 text-sm">{item.address_line}</p> : null}
      {item.description ? <p className="mt-3 text-sm">{item.description}</p> : null}

      {(item.media?.length ?? 0) > 0 ? (
        <div className="mt-4 grid grid-cols-2 gap-2">
          {(item.media ?? []).map((url) => (
            <img key={url} src={url} alt={item.title} className="h-40 w-full object-cover" />
          ))}
        </div>
      ) : null}

      {canInquire ? (
        <form
          className="mt-6 flex flex-col gap-2 border-t border-border pt-4"
          onSubmit={(e) => {
            e.preventDefault();
            if (message.trim()) inquire.mutate();
          }}
        >
          <label className="text-sm font-medium">Send inquiry to {item.host_name ?? "host"}</label>
          <Input
            required
            placeholder="Hi, is this property still available?"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
          />
          {inquire.isError ? <p className="text-sm text-danger">{inquire.error.message}</p> : null}
          <Button type="submit" disabled={inquire.isPending}>
            {t("chat.send")}
          </Button>
        </form>
      ) : null}
    </section>
  );
}
