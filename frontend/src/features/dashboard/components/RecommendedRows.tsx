import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import type { components } from "@/api/schema";
import { ListingCard } from "@/shared/components/ListingCard";
import { ButtonLink } from "@/shared/ui/ButtonLink";
import { EmptyState } from "@/shared/ui/EmptyState";

export function RecommendedRows({ items }: { items: components["schemas"]["DashboardRecommendation"][] }) {
  const { t } = useTranslation();
  if (!items.length) {
    return (
      <EmptyState
        title={t("dashboard.noRecommendations")}
        action={<ButtonLink to="/app/browse">{t("dashboard.browseListings")}</ButtonLink>}
      />
    );
  }
  return (
    <ul className="flex flex-col gap-3">
      {items.map((item) => (
        <li key={item.listing_id}>
          <Link to={`/app/browse/listings/${item.listing_id}`} className="block">
            <ListingCard listing={item} />
          </Link>
        </li>
      ))}
    </ul>
  );
}
