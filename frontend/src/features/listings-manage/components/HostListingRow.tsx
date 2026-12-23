import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { client } from "@/api/client";
import type { components } from "@/api/schema";
import { unwrap } from "@/api/unwrap";
import { ListingRow } from "@/shared/components/ListingRow";
import { formatMoney } from "@/shared/lib/format";
import { Badge } from "@/shared/ui/Badge";
import { Button } from "@/shared/ui/Button";
import { ButtonLink } from "@/shared/ui/ButtonLink";

export function HostListingRow({ item }: { item: components["schemas"]["HostListingItem"] }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const publish = useMutation({
    mutationFn: async () =>
      unwrap(
        await client.POST("/listings/{listing_id}/state", {
          params: { path: { listing_id: item.listing_id } },
          body: { to: "available" },
        }),
      ),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["me", "listings"] }),
  });

  return (
    <ListingRow
      cover={item.cover_url}
      title={item.title}
      meta={
        <span className="flex flex-wrap items-center gap-2">
          {formatMoney(item.monthly_rent)}
          <Badge>{t(`state.${item.state}`)}</Badge>
          {publish.isError ? <span className="text-danger">{publish.error.message}</span> : null}
        </span>
      }
      aside={
        <div className="flex gap-2">
          {item.state !== "available" ? (
            <Button size="sm" disabled={publish.isPending} onClick={() => publish.mutate()}>
              {t("form.publish")}
            </Button>
          ) : null}
          <ButtonLink size="sm" variant="secondary" to={`/app/listings/${item.listing_id}/edit`}>
            {t("form.edit")}
          </ButtonLink>
        </div>
      }
    />
  );
}
